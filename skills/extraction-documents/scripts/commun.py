"""Fonctions partagées par les scripts du skill extraction-documents.

Lecture de configuration.yaml et d'extraction.md, comparaison des valeurs selon le type du champ,
état de l'essai (sortie/etat.json), journal, découpe entraînement / validation.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import unicodedata
from datetime import datetime
from pathlib import Path

try:
    import yaml
except ImportError:  # lancé avec python3 au lieu de uv run
    sys.exit("PyYAML manquant : lancer ce script avec `uv run <script>` (dépendances déclarées dans l'en-tête).")

RACINE_SKILL = Path(__file__).resolve().parent.parent
TYPES = ("texte", "texte_souple", "nombre", "date", "booleen")
ENREGISTREMENTS = ("un par document", "plusieurs par document")
MESURES = ("documents", "champs", "critiques")
SOURCES = ("litellm", "openrouter", "commande", "aucune")


# ---------------------------------------------------------------- projet et fichiers

def trouver_projet(chemin: str | None) -> Path:
    """Dossier du projet : --projet, sinon le dossier courant, sinon celui où le skill est installé."""
    if chemin:
        return Path(chemin).resolve()
    courant = Path.cwd()
    if (courant / "configuration.yaml").exists():
        return courant
    installe = RACINE_SKILL.parents[2] if len(RACINE_SKILL.parents) > 2 else courant
    if (installe / "configuration.yaml").exists():
        return installe
    return courant


def charger_configuration(projet: Path) -> dict:
    with open(projet / "configuration.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def chemin_projet(projet: Path, valeur) -> Path | None:
    """Chemin de la configuration, relatif au projet s'il n'est pas absolu ; None si vide."""
    if valeur in (None, ""):
        return None
    p = Path(os.path.expanduser(str(valeur)))
    return p if p.is_absolute() else (projet / p).resolve()


def dossier_sortie(projet: Path, conf: dict) -> Path:
    return chemin_projet(projet, conf.get("sortie") or "sortie")


def sans_accent(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn")


def _cle_entete(t: str) -> str:
    t = sans_accent(t).lower().strip()
    t = re.sub(r"\(.*?\)", "", t).strip()
    return {
        "nom": "nom", "definition": "definition", "type": "type", "precision": "precision",
        "critique": "critique", "consigne de sortie": "consigne_sortie", "ou le trouver": "ou_trouver",
    }.get(t, t.replace(" ", "_"))


def lire_extraction(projet: Path) -> dict:
    """Découpe extraction.md : sections, réglages (« - clé : valeur ») et tableau des champs."""
    texte = (projet / "extraction.md").read_text(encoding="utf-8")
    texte = re.sub(r"<!--.*?-->", "", texte, flags=re.S)
    sections, courante = {}, None
    for ligne in texte.splitlines():
        if ligne.startswith("## "):
            courante = sans_accent(ligne[3:]).strip().lower()
            sections[courante] = []
        elif courante is not None:
            sections[courante].append(ligne)
    reglages = {}
    for ligne in sections.get("reglages", []):
        m = re.match(r"\s*[-*]\s*([^:]+?)\s*:\s*(.+?)\s*$", ligne)
        if m:
            reglages[sans_accent(m.group(1)).lower().strip()] = m.group(2).strip()
    champs, entetes = [], None
    for ligne in sections.get("champs", []):
        if not ligne.strip().startswith("|"):
            continue
        cellules = [c.strip() for c in ligne.strip().strip("|").split("|")]
        if all(re.fullmatch(r":?-{2,}:?", c) for c in cellules if c):
            continue
        if entetes is None:
            entetes = [_cle_entete(c) for c in cellules]
            continue
        champ = dict(zip(entetes, cellules))
        champ["nom"] = champ.get("nom", "").strip("`")
        champs.append(champ)
    return {
        "contexte": "\n".join(sections.get("contexte", [])).strip(),
        "consignes": "\n".join(sections.get("consignes generales", [])).strip(),
        "reglages": reglages,
        "champs": champs,
        "entetes": entetes or [],
    }


def plusieurs_par_document(extraction: dict) -> bool:
    return extraction["reglages"].get("enregistrements", "un par document").lower() == "plusieurs par document"


def oui(valeur) -> bool:
    return str(valeur).strip().lower() in ("oui", "true", "vrai", "1", "yes")


# ---------------------------------------------------------------- documents et jeux

def lister_documents(dossier: Path | None, extensions) -> dict[str, Path]:
    """Identifiant (nom sans extension) -> chemin, pour les fichiers du dossier aux extensions voulues."""
    if not dossier or not dossier.is_dir():
        return {}
    ext = {e.lower() if e.startswith(".") else "." + e.lower() for e in extensions}
    return {p.stem: p for p in sorted(dossier.iterdir()) if p.is_file() and p.suffix.lower() in ext}


def lister_reponses(dossier: Path | None) -> dict[str, Path]:
    if not dossier or not dossier.is_dir():
        return {}
    return {p.stem: p for p in sorted(dossier.glob("*.json"))}


def decouper(ids: list[str], part: float) -> tuple[list[str], list[str]]:
    """Découpe stable : ordre fixé par l'empreinte de chaque identifiant, la validation prend les premiers."""
    ordre = sorted(ids, key=lambda i: hashlib.sha256(i.encode()).hexdigest())
    n_val = max(1, round(len(ids) * part)) if ids else 0
    validation = sorted(ordre[:n_val])
    return sorted(set(ids) - set(validation)), validation


def empreinte_dossier(dossier: Path | None) -> str | None:
    if not dossier or not dossier.is_dir():
        return None
    h = hashlib.sha256()
    for p in sorted(dossier.rglob("*")):
        if p.is_file():
            h.update(str(p.relative_to(dossier)).encode())
            h.update(hashlib.sha256(p.read_bytes()).digest())
    return h.hexdigest()


def empreinte_fichier(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:12]


# ---------------------------------------------------------------- comparaison

def _texte_souple(t: str) -> str:
    return re.sub(r"\s+", " ", sans_accent(t).casefold()).strip()


def est_nombre(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def comparer(obtenu, attendu, champ: dict) -> bool:
    """Vrai si la valeur obtenue est juste pour ce champ, selon son type."""
    if attendu is None or obtenu is None:
        return attendu is None and obtenu is None
    genre = champ.get("type", "texte").strip().lower()
    if genre == "nombre":
        if not (est_nombre(obtenu) and est_nombre(attendu)):
            return False
        precision = str(champ.get("precision", "")).strip()
        if precision.isdigit():
            d = int(precision)
            return round(obtenu + 0.0, d) == round(attendu + 0.0, d)
        return abs(obtenu - attendu) <= 1e-9 * max(1.0, abs(attendu))
    if genre == "booleen":
        return isinstance(obtenu, bool) and obtenu == attendu
    if not isinstance(obtenu, str) or not isinstance(attendu, str):
        return obtenu == attendu
    if genre == "texte_souple":
        return _texte_souple(obtenu) == _texte_souple(attendu)
    return obtenu.strip() == attendu.strip()


# ---------------------------------------------------------------- état et journal

def charger_etat(sortie: Path) -> dict | None:
    p = sortie / "etat.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def ecrire_etat(sortie: Path, etat: dict) -> None:
    sortie.mkdir(parents=True, exist_ok=True)
    tmp = sortie / "etat.json.tmp"
    tmp.write_text(json.dumps(etat, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(sortie / "etat.json")


def maintenant() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


ENTETE_JOURNAL = (
    "# Journal des essais\n\n"
    "| Essai | Date | Jeu | Score | Champs justes | Secondes par document | Recette | Changement |\n"
    "|---|---|---|---|---|---|---|---|\n"
)


def ajouter_journal(sortie: Path, cellules: list) -> None:
    p = sortie / "journal.md"
    if not p.exists():
        p.write_text(ENTETE_JOURNAL, encoding="utf-8")
    ligne = "| " + " | ".join(str(c).replace("|", "/").replace("\n", " ") for c in cellules) + " |\n"
    with open(p, "a", encoding="utf-8") as f:
        f.write(ligne)


def version_recette(sortie: Path) -> str:
    """Empreinte de SKILL.md ; une copie de chaque version vue est gardée dans sortie/recettes/."""
    skill = RACINE_SKILL / "SKILL.md"
    if not skill.exists():
        return "inconnue"
    v = empreinte_fichier(skill)
    copie = sortie / "recettes" / f"SKILL-{v}.md"
    if not copie.exists():
        copie.parent.mkdir(parents=True, exist_ok=True)
        copie.write_bytes(skill.read_bytes())
    return v


def commit_programme(programme: Path) -> str | None:
    """Commit courant du programme (suivi de « +modifs » si des fichiers ne sont pas commités)."""
    if not (programme / ".git").exists():
        return None
    try:
        tete = subprocess.run(["git", "-C", str(programme), "rev-parse", "--short", "HEAD"],
                              capture_output=True, text=True, check=True).stdout.strip()
        sale = subprocess.run(["git", "-C", str(programme), "status", "--porcelain"],
                              capture_output=True, text=True, check=True).stdout.strip()
        return tete + ("+modifs" if sale else "")
    except subprocess.CalledProcessError:
        return None


def pourcent(x) -> str:
    return "-" if x is None else f"{100 * x:.1f} %"
