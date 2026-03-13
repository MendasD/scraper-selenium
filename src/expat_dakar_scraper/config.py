"""Configuration centralisée du scraper."""

# URLs 
BASE_URL       = "https://www.expat-dakar.com"
IMMOBILIER_URL = f"{BASE_URL}/immobilier"

# HTTP 
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

# Comportement 
REQUEST_DELAY  = 1.5      # secondes entre chaque requête
MAX_PAGES      = None     # None = toutes les pages

# Fichiers de sortie 
OUTPUT_CSV   = "courtiers_whatsapp.csv"
OUTPUT_EXCEL = "courtiers_whatsapp.xlsx"
