"""Modèles de données."""
from dataclasses import dataclass


@dataclass
class Courtier:
    nom:            str = ""
    whatsapp:       str = ""
    email:          str = ""
    titre_annonce:  str = ""
    commune:        str = ""
    prix:           str = ""
    url_annonce:    str = ""
    region:        str = ""
