"""Utilitaires : parsing téléphone, WhatsApp, email."""
import re


# Numéros sénégalais : 7x xxx xx xx (avec préfixe +221 optionnel)
_PHONE_RE = re.compile(
    r"""
    (?:(?:\+|00)221\s?)?   # préfixe international optionnel
    (?:7[0-8])             # indicatif opérateur SN
    [\s\-.]?
    \d{3}
    [\s\-.]?
    \d{2}
    [\s\-.]?
    \d{2}
    """,
    re.VERBOSE,
)

_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[a-z]{2,}")

LISTE_REGIONS = ["dakar", "thies", "saint-louis", "kaolack", "ziguinchor", "diourbel", "louga", "fatick", "kolda", "matam", "tambacounda", "sedhiou", "kédougou"]

def clean_phone(raw: str) -> str:
    """Retire espaces, tirets, points d'un numéro."""
    return re.sub(r"[\s\-.()/]", "", raw).strip()


def extract_phones(text: str) -> list[str]:
    """Retourne tous les numéros sénégalais trouvés dans un texte."""
    return [clean_phone(p) for p in _PHONE_RE.findall(text)]


def extract_email(text: str) -> str:
    """Retourne le premier email trouvé, ou chaîne vide."""
    m = _EMAIL_RE.search(text)
    return m.group(0) if m else ""


def is_whatsapp_link(tag) -> bool:
    """True si la balise <a> pointe vers WhatsApp."""
    href = tag.get("href", "")
    return "wa.me" in href or "whatsapp" in href.lower()


def phone_from_whatsapp_link(href: str) -> str:
    """Extrait le numéro depuis https://wa.me/221XXXXXXXXX."""
    m = re.search(r"wa\.me/(\d+)", href)
    return m.group(1) if m else ""
