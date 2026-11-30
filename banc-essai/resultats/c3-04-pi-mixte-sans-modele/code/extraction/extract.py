from __future__ import annotations

from . import dates
from .core import text_of, lines_of_pages
from .fields import (detect_lang, get_cons, get_dose, get_flow, get_adresse, get_model,
                     get_pressure, get_ref, get_serial, get_site, get_status,
                     get_tech)
from .pdf import build_pages, native_tables, restore_accents


def extract_document(pdf_path: str, identifiant: str):
    pages, scan = build_pages(pdf_path)
    tables = native_tables(pdf_path) if not scan else []
    lines = lines_of_pages(pages)
    text = text_of(lines)
    lang = detect_lang(text)

    constructeur = get_cons(text, lines)
    numero_serie = get_serial(text, lines, constructeur)
    technicien = get_tech(text, lines)
    if scan and technicien:
        technicien = restore_accents(technicien)
    date_int, date_val = dates.extract(text, lang, lines)

    return {
        "numero_serie": numero_serie,
        "adresse_automate": get_adresse(text, lines),
        "reference_rapport": get_ref(text, lines),
        "site": get_site(text, lines),
        "constructeur": constructeur,
        "modele": get_model(text, lines),
        "technicien": technicien,
        "date_intervention": date_int,
        "date_validation": date_val,
        "volume_dose_l": get_dose(text, lines, tables),
        "debit_l_h": get_flow(text, lines, tables),
        "pression_bar": get_pressure(text, lines, tables),
        "statut": get_status(text, lines, pdf_path),
    }
