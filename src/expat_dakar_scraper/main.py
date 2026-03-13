"""Point d'entrée principal — appelé par `uv run scraper`."""
import argparse
import logging
import time

import expat_dakar_scraper.config as cfg
from expat_dakar_scraper.scraper import RequestsScraper, SeleniumScraper
from expat_dakar_scraper.exporter import export
from expat_dakar_scraper.utils import LISTE_REGIONS
from expat_dakar_scraper.models import Courtier


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)

def _parse_args():
    p = argparse.ArgumentParser(
        description="Scraper contacts WhatsApp courtiers — Expat-Dakar"
    )
    p.add_argument(
        "--selenium", action="store_true",
        help="Utiliser Selenium / Chrome headless au lieu de requests",
    )
    p.add_argument(
        "--pages", type=int, default=None,
        help="Nombre max de pages à scraper (défaut: toutes)",
    )
    return p.parse_args()


def run_fast():
    """Mode requests + BeautifulSoup."""
    results :list[Courtier] = []
    for region in LISTE_REGIONS:
        print(f"📍 Scraping région : {region}")
        results.extend(RequestsScraper().run(region=region))
        time.sleep(cfg.REQUEST_DELAY * 2)  # pause plus longue entre les régions
    export(results)


def run_selenium():
    """Mode Selenium : Chrome headless."""
    results :list[Courtier] = []
    for region in LISTE_REGIONS:
        print(f"📍 Scraping région : {region}")
        results.extend(SeleniumScraper().run(region=region))
        time.sleep(cfg.REQUEST_DELAY * 2)  # pause plus longue entre les régions
    export(results)


def main():
    args = _parse_args()
    cfg.MAX_PAGES = args.pages

    print("Paramètres : ")
    print(f"  📄 Pages max : {cfg.MAX_PAGES}")
    print(f"  🕒 Délai entre requêtes : {cfg.REQUEST_DELAY}")

    if args.selenium:
        print("🚀 Mode Selenium (Chrome headless)")
        run_selenium()
    else:
        print("🚀 Mode Requests + BeautifulSoup")
        run_fast()


if __name__ == "__main__":
    main()
