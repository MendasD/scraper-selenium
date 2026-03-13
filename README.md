# expat-dakar-scraper

Collecte les numéros WhatsApp et contacts des courtiers immobiliers sur Expat-Dakar.

## Prérequis — installer uv (une seule fois)

```bash
# macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows (PowerShell)
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
```

## Installation

```bash
cd expat_dakar_scraper
uv sync        # crée le venv + installe toutes les dépendances automatiquement
```

C'est tout. Pas de `pip install`, pas d'activation de venv.

## Utilisation

```bash
uv run scraper                  # mode rapide (requests + BS4)
uv run scraper --pages 5        # tester sur 5 pages
uv run scraper --selenium       # mode Selenium (JS dynamique)
uv run python -m expat_dakar_scraper --pages 10
```

Résultats exportés dans `courtiers_whatsapp.csv` et `courtiers_whatsapp.xlsx`.

## Structure

```
expat_dakar_scraper/
├── pyproject.toml                  ← dépendances + scripts
├── uv.lock                         ← versions verrouillées
└── src/expat_dakar_scraper/
    ├── config.py                   ← URLs, délais, fichiers de sortie
    ├── models.py                   ← dataclass Courtier
    ├── utils.py                    ← regex téléphone / WhatsApp / email
    ├── scraper.py                  ← BS4 + Selenium
    ├── exporter.py                 ← CSV / Excel
    └── main.py                     ← CLI
```

## Commandes uv à retenir

```bash
uv sync                         # installer les dépendances
uv add httpx                    # ajouter une lib
uv add --dev pytest             # ajouter une lib de dev
uv remove selenium              # supprimer une lib
uv pip list                     # voir ce qui est installé
uv add requests@latest          # mettre à jour une lib
uv run --with requests script.py  # one-shot sans projet
```
