"""
Scraping Expat-Dakar — structure HTML du site.

URL de base  : https://www.expat-dakar.com/immobilier/dakar?page=N

Pagination   : nav[data-t-pagination-position=bottom] > ul.pagination
                 → avant-dernier <li> = dernière page

Cartes       : div.listings-cards__list-item  (sauf --push-notification)
  └─ div > a[href]                            → lien de l'annonce
       └─ div.listing-card__content
            └─ div.listing-card__content__inner
                 └─ div.listing-card__info-bar
                      └─ div.listing-card__info-bar__contact
                           └─ object.listing-card__contact--whatsapp
                                └─ div.listing-card__contact__container
                                     └─ a[data-whatsapp]              → lien WA
"""
import logging
import time
from typing import Optional
from urllib.parse import urlparse, parse_qs

import requests
from bs4 import BeautifulSoup

from .config import BASE_URL, IMMOBILIER_URL, HEADERS, REQUEST_DELAY, MAX_PAGES
from .models import Courtier
from .utils import extract_email, phone_from_whatsapp_link

log = logging.getLogger(__name__)

# URL de base pour la pagination
_LISTING_URL = "https://www.expat-dakar.com/immobilier/dakar"


# HELPERS
def _phone_from_wa_link(href: str) -> str:
    """
    Extrait le numéro depuis :
      https://wa.me/221XXXXXXXXX?...
      ou attribut data-whatsapp="221XXXXXXXXX"
    """
    # wa.me/NUMERO
    parsed = urlparse(href)
    if parsed.netloc == "wa.me":
        return parsed.path.lstrip("/")
    # fallback regex
    return phone_from_whatsapp_link(href)


def _parse_whatsapp_from_card(card) -> str:
    """
    Parcourt la hiérarchie exacte de la carte pour trouver le lien WhatsApp.

    div.listing-card__info-bar__contact
      └─ object.listing-card__contact--whatsapp
           └─ div.listing-card__contact__container
                └─ a[data-whatsapp]
    """
    contact_bar = card.select_one(".listing-card__info-bar__contact")
    if not contact_bar:
        return ""

    wa_obj = contact_bar.select_one(".listing-card__contact--whatsapp")
    if not wa_obj:
        return ""

    container = wa_obj.select_one(".listing-card__contact__container")
    if not container:
        return ""

    a_tag = container.find("a", attrs={"data-whatsapp": True})
    if not a_tag:
        return ""

    # data-whatsapp contient directement le numéro ou un lien
    raw = a_tag["data-whatsapp"]
    if raw.startswith("http"):
        return _phone_from_wa_link(raw)
    return raw.strip()


# SCRAPER Requests + BeautifulSoup
class RequestsScraper:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(HEADERS)

    def _get(self, url: str) -> Optional[BeautifulSoup]:
        try:
            r = self.session.get(url, timeout=15)
            r.raise_for_status()
            return BeautifulSoup(r.text, "html.parser")
        except requests.RequestException as e:
            log.error(f"Erreur requête {url}: {e}")
            return None

    # Pagination

    def get_max_pages(self, soup: BeautifulSoup) -> int:
        """
        Lit la pagination en bas de page :
          nav[data-t-pagination-position=bottom] > ul.pagination
          → avant-dernier <li> → texte du <a> → int
        """
        nav = soup.find("nav", attrs={"data-t-pagination-position": "bottom"})
        if not nav:
            log.warning("Pagination introuvable — on suppose 1 page")
            return 1

        items = nav.select("ul.pagination > li")
        # Le dernier li = "Suivant", l'avant-dernier = dernière page numérotée
        if len(items) < 2:
            return 1

        last_numbered = items[-2]
        a_tag = last_numbered.find("a")
        if not a_tag:
            return 1

        try:
            return int(a_tag.get_text(strip=True))
        except ValueError:
            log.warning(f"Impossible de parser le nb de pages : '{a_tag.get_text()}'")
            return 1

    # Extraction des contacts sur une page 

    def scrape_page(self, page: int, region: str="dakar") -> list[Courtier]:
        """
        Extrait tous les contacts WhatsApp directement depuis les cartes
        de la page listing — sans visiter chaque annonce individuellement.
        """
        url  = f"{IMMOBILIER_URL}/{region}/?page={page}"
        soup = self._get(url)
        if not soup:
            return []

        results: list[Courtier] = []

        # Toutes les cartes, sauf les push-notifications
        all_items = soup.select("div.listings-cards__list-item")
        cards = [
            item for item in all_items
            if "listings-cards__list-item--push-notification" not in item.get("class", [])
        ]

        log.info(f"Page {page:>3} → {len(cards)} cartes")

        for card in cards:
            c = Courtier()

            c.region = region

            # Lien de l'annonce 
            # La première <a> dans la carte pointe vers l'annonce
            a_link = card.find("a", href=True)
            if a_link:
                href = a_link["href"]
                c.url_annonce = href if href.startswith("http") else BASE_URL + href

            #  WhatsApp 
            c.whatsapp = _parse_whatsapp_from_card(card)

            # Titre (texte du lien principal ou h2/h3 dans la carte)
            titre_tag = card.select_one(
                ".listing-card__title, h2, h3, [class*='title']"
            )
            if titre_tag:
                c.titre_annonce = titre_tag.get_text(strip=True)

            #  Commune / localisation 
            loc_tag = card.select_one(
                ".listing-card__location, [class*='location'], [class*='commune']"
            )
            if loc_tag:
                c.commune = loc_tag.get_text(strip=True)

            # Prix 
            prix_tag = card.select_one(
                ".listing-card__price, [class*='price'], [class*='prix']"
            )
            if prix_tag:
                c.prix = prix_tag.get_text(strip=True)

            # On garde uniquement les cartes avec un WhatsApp détecté
            if c.whatsapp:
                results.append(c)
                log.debug(f"  ✓ WA:{c.whatsapp} | {c.titre_annonce[:40]}")

        return results

    # Runner principal 

    def run(self, region: str = "dakar") -> list[Courtier]:
        # Charger la page 1 pour connaître le nombre total de pages
        url_p1 = f"{IMMOBILIER_URL}/{region}/?page=1"
        soup_p1 = self._get(url_p1)
        if not soup_p1:
            log.error("Impossible de charger la première page.")
            return []

        total_pages = self.get_max_pages(soup_p1)
        if MAX_PAGES is not None:
            total_pages = min(total_pages, MAX_PAGES)

        log.info(f"📄 {total_pages} page(s) à scraper")

        all_results: list[Courtier] = []

        # Page 1 déjà chargée — on l'exploite directement
        all_results.extend(self._extract_from_soup(soup_p1, page=1, region=region))
        time.sleep(REQUEST_DELAY)

        for page in range(2, total_pages + 1):
            results = self.scrape_page(page, region=region)
            all_results.extend(results)
            time.sleep(REQUEST_DELAY)

        log.info(f"--- Total contacts collectés : {len(all_results)}")
        return all_results

    def _extract_from_soup(self, soup: BeautifulSoup, page: int, region: str = "dakar") -> list[Courtier]:
        """Même logique que scrape_page() mais sur un soup déjà chargé."""
        results: list[Courtier] = []

        all_items = soup.select("div.listings-cards__list-item")
        cards = [
            item for item in all_items
            if "listings-cards__list-item--push-notification" not in item.get("class", [])
        ]

        log.info(f"Page {page:>3} → {len(cards)} cartes")

        for card in cards:
            c = Courtier()

            c.region = region

            a_link = card.find("a", href=True)
            if a_link:
                href = a_link["href"]
                c.url_annonce = href if href.startswith("http") else BASE_URL + href

            c.whatsapp = _parse_whatsapp_from_card(card)

            titre_tag = card.select_one(".listing-card__title, h2, h3, [class*='title']")
            if titre_tag:
                c.titre_annonce = titre_tag.get_text(strip=True)

            loc_tag = card.select_one(".listing-card__location, [class*='location']")
            if loc_tag:
                c.commune = loc_tag.get_text(strip=True)

            prix_tag = card.select_one(".listing-card__price, [class*='price']")
            if prix_tag:
                c.prix = prix_tag.get_text(strip=True)

            if c.whatsapp:
                results.append(c)

        return results

################################################################
# MODE SELENIUM — Chrome headless
################################################################
# Selenium pilote un vrai navigateur Chrome, ce qui permet de :
#   * contourner les protections anti-bot basées sur JS
#   * voir exactement ce qu'un humain voit (DOM rendu)
#   * interagir avec des éléments dynamiques (clics, scroll…)
#
# Ici on applique exactement la même logique de sélection CSS
# que RequestsScraper, mais sur le HTML rendu par Chrome.
################################################################

class SeleniumScraper:
    def __init__(self):
        # Import ici pour ne pas planter si Selenium n'est pas installé
        # et que l'utilisateur utilise le mode requests
        from selenium import webdriver
        from selenium.webdriver.chrome.service import Service
        from selenium.webdriver.chrome.options import Options
        from webdriver_manager.chrome import ChromeDriverManager

        opts = Options()
        opts.add_argument("--headless=new")          # pas de fenêtre visible
        opts.add_argument("--no-sandbox")
        opts.add_argument("--disable-dev-shm-usage")
        opts.add_argument("--disable-blink-features=AutomationControlled")  # discrétion
        opts.add_experimental_option("excludeSwitches", ["enable-automation"])
        opts.add_argument(f"user-agent={HEADERS['User-Agent']}")

        # webdriver-manager télécharge automatiquement le bon chromedriver
        self.driver = webdriver.Chrome(
            service=Service(ChromeDriverManager().install()),
            options=opts,
        )
        log.info("✓ Chrome headless démarré")

    # Chargement d'une page avec attente explicite 

    def _load_page(self, url: str) -> BeautifulSoup:
        """
        Charge une URL et attend que les cartes soient présentes dans le DOM.
        Retourne un BeautifulSoup du HTML rendu.
        """
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC

        self.driver.get(url)

        # On attend qu'au moins une carte soit présente avant de parser
        # Si le site charge en JS, c'est ici que Selenium fait la différence
        try:
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located(
                    (By.CSS_SELECTOR, "div.listings-cards__list-item")
                )
            )
        except Exception:
            log.warning(f"Timeout en attendant les cartes sur : {url}")

        # On passe le HTML rendu à BeautifulSoup — même parseur qu'en mode requests
        return BeautifulSoup(self.driver.page_source, "html.parser")

    # Pagination

    def _get_max_pages(self, soup: BeautifulSoup) -> int:
        """Même logique que RequestsScraper.get_max_pages()."""
        nav = soup.find("nav", attrs={"data-t-pagination-position": "bottom"})
        if not nav:
            return 1
        items = nav.select("ul.pagination > li")
        if len(items) < 2:
            return 1
        try:
            return int(items[-2].find("a").get_text(strip=True))
        except (ValueError, AttributeError):
            return 1

    # Extraction des cartes

    def _extract_from_soup(self, soup: BeautifulSoup, page: int, region: str="dakar") -> list[Courtier]:
        """
        Même sélecteurs CSS que RequestsScraper._extract_from_soup().
        La seule différence : le soup vient du DOM rendu par Chrome.
        """
        results: list[Courtier] = []

        all_items = soup.select("div.listings-cards__list-item")
        cards = [
            item for item in all_items
            if "listings-cards__list-item--push-notification" not in item.get("class", [])
        ]

        log.info(f"Page {page:>3} → {len(cards)} cartes")

        for card in cards:
            c = Courtier()

            c.region = region

            a_link = card.find("a", href=True)
            if a_link:
                href = a_link["href"]
                c.url_annonce = href if href.startswith("http") else BASE_URL + href

            c.whatsapp = _parse_whatsapp_from_card(card)

            if titre_tag := card.select_one(".listing-card__title, h2, h3, [class*='title']"):
                c.titre_annonce = titre_tag.get_text(strip=True)

            if loc_tag := card.select_one(".listing-card__location, [class*='location']"):
                c.commune = loc_tag.get_text(strip=True)

            if prix_tag := card.select_one(".listing-card__price, [class*='price']"):
                c.prix = prix_tag.get_text(strip=True)

            if c.whatsapp:
                results.append(c)
                log.debug(f"  ✓ WA:{c.whatsapp} | {c.titre_annonce[:40]}")

        return results

    # Runner principal

    def run(self, region : str="dakar") -> list[Courtier]:
        all_results: list[Courtier] = []

        try:
            # Page 1 : on en profite pour lire le nombre total de pages
            url_p1 = f"{IMMOBILIER_URL}/{region}/?page=1"
            log.info(f"Chargement page 1 : {url_p1}")
            soup_p1 = self._load_page(url_p1)

            total_pages = self._get_max_pages(soup_p1)
            if MAX_PAGES is not None:
                total_pages = min(total_pages, MAX_PAGES)

            log.info(f"📄 {total_pages} page(s) à scraper")

            all_results.extend(self._extract_from_soup(soup_p1, page=1, region=region))
            time.sleep(REQUEST_DELAY)

            for page in range(2, total_pages + 1):
                url = f"{IMMOBILIER_URL}/{region}/?page={page}"
                log.info(f"Chargement page {page} : {url}")
                soup = self._load_page(url)
                all_results.extend(self._extract_from_soup(soup, page, region=region))
                time.sleep(REQUEST_DELAY)

        finally:
            # Toujours fermer le navigateur, même en cas d'erreur
            self.driver.quit()
            log.info("✓ Chrome fermé")

        log.info(f"✅ Total contacts collectés : {len(all_results)}")
        return all_results
