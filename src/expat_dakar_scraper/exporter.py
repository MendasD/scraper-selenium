"""Export des résultats en CSV et Excel."""
import csv
import logging
from dataclasses import asdict

import pandas as pd

from .config import OUTPUT_CSV, OUTPUT_EXCEL
from .models import Courtier

log = logging.getLogger(__name__)

COLUMNS_FR = {
    "nom":           "Nom",
    "whatsapp":      "WhatsApp",
    "email":         "Email",
    "titre_annonce": "Titre annonce",
    "commune":       "Commune",
    "prix":          "Prix",
    "url_annonce":   "URL annonce",
}


def deduplicate(courtiers: list[Courtier]) -> list[Courtier]:
    seen, unique = set(), []
    for c in courtiers:
        if c.whatsapp and c.whatsapp not in seen:
            seen.add(c.whatsapp)
            unique.append(c)
    return unique


def export(courtiers: list[Courtier]) -> None:
    if not courtiers:
        log.warning("Aucun contact trouvé.")
        return

    unique = deduplicate(courtiers)
    rows   = [asdict(c) for c in unique]

    log.info(f"\n{'─'*50}")
    log.info(f"Total collectés : {len(courtiers)}")
    log.info(f"Uniques         : {len(unique)}")
    log.info(f"{'─'*50}")

    # CSV 
    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    log.info(f"✓ CSV   → {OUTPUT_CSV}")

    # Excel 
    df = pd.DataFrame(rows).rename(columns=COLUMNS_FR)
    df.to_excel(OUTPUT_EXCEL, index=False)
    log.info(f"✓ Excel → {OUTPUT_EXCEL}")

    # Aperçu terminal
    print("\n=== Aperçu (10 premiers) : ===")
    print(df[["Nom", "WhatsApp", "Commune", "Titre annonce"]].head(10).to_string(index=False))
