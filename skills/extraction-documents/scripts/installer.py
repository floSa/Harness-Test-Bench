"""Installe le skill dans un projet (bibliothèque standard seule).

Usage : python3 installer.py <dossier du projet> [--mettre-a-jour]

- copie le skill dans <projet>/.agents/skills/extraction-documents/ (lu par OpenCode et Antigravity) ;
- crée le lien <projet>/.claude/skills/extraction-documents vers cette copie (lu par Claude Code) ;
- copie les modèles configuration.yaml et extraction.md dans le projet s'ils n'y sont pas.

--mettre-a-jour remplace les scripts, références et modèles de la copie, mais garde son SKILL.md
(qui porte les consignes supplémentaires du data scientist) ; le SKILL.md du skill d'origine est
alors écrit à côté, sous le nom SKILL.nouveau.md, pour comparaison.
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

SOURCE = Path(__file__).resolve().parent.parent
NOM = SOURCE.name
IGNORER = shutil.ignore_patterns("__pycache__", "*.pyc", "evals")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("projet")
    ap.add_argument("--mettre-a-jour", action="store_true")
    a = ap.parse_args()
    projet = Path(a.projet).resolve()
    projet.mkdir(parents=True, exist_ok=True)
    cible = projet / ".agents" / "skills" / NOM
    if cible.exists() and not a.mettre_a_jour:
        print(f"Skill déjà installé dans {cible} : --mettre-a-jour pour remplacer ses scripts en gardant SKILL.md.")
        return 1
    if cible.exists():
        for sous in ("scripts", "references", "modeles"):
            shutil.rmtree(cible / sous, ignore_errors=True)
            shutil.copytree(SOURCE / sous, cible / sous, ignore=IGNORER)
        shutil.copy2(SOURCE / "README.md", cible / "README.md")
        shutil.copy2(SOURCE / "SKILL.md", cible / "SKILL.nouveau.md")
        print(f"Skill mis à jour dans {cible} (SKILL.md gardé ; version d'origine : SKILL.nouveau.md).")
    else:
        shutil.copytree(SOURCE, cible, ignore=IGNORER)
        print(f"Skill copié dans {cible}")
    lien = projet / ".claude" / "skills" / NOM
    if not lien.exists() and not lien.is_symlink():
        lien.parent.mkdir(parents=True, exist_ok=True)
        lien.symlink_to(Path("..", "..", ".agents", "skills", NOM))
        print(f"Lien créé : {lien} -> .agents/skills/{NOM}")
    for f in ("configuration.yaml", "extraction.md"):
        if not (projet / f).exists():
            shutil.copy2(SOURCE / "modeles" / f, projet / f)
            print(f"Modèle copié : {projet / f} (à remplir)")
    print("\nSuite : remplir configuration.yaml et extraction.md, ouvrir le harnais dans "
          f"{projet} et demander : « Fais l'extraction décrite dans extraction.md ».")
    return 0


if __name__ == "__main__":
    sys.exit(main())
