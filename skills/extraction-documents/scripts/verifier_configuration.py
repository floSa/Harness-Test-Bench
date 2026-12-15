# /// script
# requires-python = ">=3.12"
# dependencies = ["pyyaml"]
# ///
"""Vérifie configuration.yaml et extraction.md, puis prépare le dossier de sortie.

Usage : uv run verifier_configuration.py [--projet DOSSIER] [--json]

Configuration incomplète : liste numérotée des problèmes, chacun avec la question à poser à
l'utilisateur ; code de retour 1. L'agent pose les questions une par une, écrit les réponses dans
le bon fichier et relance ce script ; rien ne démarre avant une configuration valide.

Configuration valide : résumé des règles en clair (à relire après une compaction), puis
préparation de la sortie : sortie/jeux/entrainement et sortie/jeux/validation (liens vers les
documents), sortie/etat.json au premier passage (heure de départ, dépense de départ, empreinte
du test). Code de retour 0.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import commun  # noqa: E402
from consommation import mesurer_depense  # noqa: E402


class Constat:
    def __init__(self):
        self.problemes: list[dict] = []
        self.avertissements: list[str] = []

    def manque(self, fichier: str, cle: str, probleme: str, question: str):
        self.problemes.append({"fichier": fichier, "cle": cle, "probleme": probleme, "question": question})

    def avertir(self, texte: str):
        self.avertissements.append(texte)


def _nombre(v) -> bool:
    return commun.est_nombre(v)


def verifier_configuration(projet: Path, conf: dict, c: Constat) -> None:
    F = "configuration.yaml"
    doc = conf.get("documents") or {}
    ext = doc.get("extensions") or []
    if not ext:
        c.manque(F, "documents.extensions", "extensions des documents absentes",
                 "Quelles extensions ont les documents à traiter (par exemple .pdf) ?")
    entr = commun.chemin_projet(projet, doc.get("entrainement"))
    if not entr or not entr.is_dir():
        c.manque(F, "documents.entrainement", "dossier d'entraînement absent ou introuvable",
                 "Dans quel dossier se trouvent les documents d'entraînement ?")
    elif ext and not commun.lister_documents(entr, ext):
        c.manque(F, "documents.entrainement", f"aucun document {ext} dans {entr}",
                 "Le dossier d'entraînement ne contient aucun document de ces extensions : quel est le bon dossier ?")
    rep = commun.chemin_projet(projet, doc.get("reponses"))
    if not rep or not rep.is_dir() or not commun.lister_reponses(rep):
        c.manque(F, "documents.reponses", "aucune réponse attendue (dossier absent ou sans fichier <identifiant>.json)",
                 "Où sont les réponses attendues (un fichier <identifiant>.json par document) ? "
                 "S'il n'y en a pas, il faut en annoter au moins une vingtaine avant de commencer.")
    val = doc.get("validation")
    if val not in (None, ""):
        p = commun.chemin_projet(projet, val)
        if not p.is_dir():
            c.manque(F, "documents.validation", f"dossier de validation introuvable : {p}",
                     "Quel est le dossier de validation (ou laisser vide pour le prélever sur l'entraînement) ?")
    else:
        part = doc.get("part_validation", 0.2)
        if not _nombre(part) or not 0 < part <= 0.5:
            c.manque(F, "documents.part_validation", "part de validation hors de ]0 ; 0,5]",
                     "Quelle part des documents d'entraînement mettre de côté pour la validation (entre 0,1 et 0,5) ?")
    for cle in ("test", "reponses_test", "referentiels"):
        v = doc.get(cle)
        if v not in (None, "") and not commun.chemin_projet(projet, v).exists():
            c.manque(F, f"documents.{cle}", f"chemin introuvable : {v}", f"Quel est le bon chemin pour documents.{cle} ?")
    if doc.get("test") in (None, ""):
        c.avertir("aucun jeu de test : le score final reposera sur la validation, que l'agent a pu regarder")

    for bloc in ("impose", "interdit"):
        b = conf.get(bloc) or {}
        for cle in ("paquets", "sites"):
            if b.get(cle) is not None and not isinstance(b.get(cle), list):
                c.manque(F, f"{bloc}.{cle}", "doit être une liste", f"Quelle liste pour {bloc}.{cle} ?")
        for o in (b.get("outils") or []):
            if not isinstance(o, dict) or not o.get("nom") or not o.get("commande"):
                c.manque(F, f"{bloc}.outils", "outil sans nom ou sans commande",
                         "Pour chaque outil : quel nom, quelle commande et où est sa documentation ?")

    m = conf.get("modeles") or {}
    for i, d in enumerate(m.get("distants") or []):
        manque = [k for k in ("nom", "adresse", "modele", "variable_cle") if not d.get(k)]
        if manque:
            c.manque(F, f"modeles.distants[{i}]", f"champs manquants : {', '.join(manque)}",
                     f"Pour le modèle n° {i + 1} : adresse (API compatible OpenAI), nom du modèle et nom de la "
                     "variable d'environnement qui contient la clé ?")
        if re.fullmatch(r"(sk-|eyJ)[\w\-.]{10,}", str(d.get("variable_cle", ""))):
            c.manque(F, f"modeles.distants[{i}].variable_cle", "une clé semble écrite en clair",
                     "Retirer la clé du fichier : quel est le NOM de la variable d'environnement qui la contient ?")

    cons = conf.get("consommation") or {}
    source = str(cons.get("source") or "aucune").lower()
    if source not in commun.SOURCES:
        c.manque(F, "consommation.source", f"source inconnue : {source}",
                 f"Comment mesurer la dépense : {', '.join(commun.SOURCES)} ?")
    elif source in ("litellm", "openrouter") and not cons.get("variable_cle"):
        c.manque(F, "consommation.variable_cle", "variable de la clé absente",
                 "Quel est le nom de la variable d'environnement de la clé dont on mesure la dépense ?")
    elif source == "litellm" and not cons.get("adresse"):
        c.manque(F, "consommation.adresse", "adresse du relais absente", "Quelle est l'adresse du relais LiteLLM ?")
    elif source == "commande" and not cons.get("commande"):
        c.manque(F, "consommation.commande", "commande absente", "Quelle commande affiche la dépense ?")

    a = conf.get("arret") or {}
    if not _nombre(a.get("duree_heures")) or a["duree_heures"] <= 0:
        c.manque(F, "arret.duree_heures", "durée maximale absente", "Combien d'heures de travail au plus ?")
    if a.get("budget_dollars") is not None and (not _nombre(a["budget_dollars"]) or a["budget_dollars"] <= 0):
        c.manque(F, "arret.budget_dollars", "budget invalide", "Quel budget maximal, en dollars ?")
    if a.get("budget_dollars") and source == "aucune":
        c.avertir("budget déclaré mais dépense non mesurable (consommation.source : aucune) : "
                  "l'arrêt au budget ne pourra pas être contrôlé")
    if a.get("objectif") is not None and (not _nombre(a["objectif"]) or not 0 < a["objectif"] <= 1):
        c.manque(F, "arret.objectif", "objectif hors de ]0 ; 1]", "Quel score viser, entre 0 et 1 ?")
    if a.get("essais_sans_progres") is not None and (not isinstance(a["essais_sans_progres"], int)
                                                     or a["essais_sans_progres"] < 1):
        c.manque(F, "arret.essais_sans_progres", "doit être un entier positif",
                 "Après combien d'essais de suite sans progrès faut-il s'arrêter ?")
    if a.get("livrer_avant") is not None and (not _nombre(a["livrer_avant"]) or not 0 < a["livrer_avant"] < 1):
        c.manque(F, "arret.livrer_avant", "doit être entre 0 et 1",
                 "Avant quelle part de la durée ou du budget faut-il avoir livré une première version ?")
    if str(a.get("mesure", "documents")) not in commun.MESURES:
        c.manque(F, "arret.mesure", "mesure inconnue",
                 f"Quel score compte : {', '.join(commun.MESURES)} ?")


def verifier_extraction(projet: Path, conf: dict, c: Constat) -> dict | None:
    F = "extraction.md"
    if not (projet / F).exists():
        c.manque(F, "-", "fichier absent", "Copier le modèle extraction.md dans le projet : quel est le problème à traiter ?")
        return None
    ex = commun.lire_extraction(projet)
    if not ex["contexte"]:
        c.manque(F, "Contexte", "section vide", "En deux phrases : quels documents, et à quoi servent les valeurs extraites ?")
    enr = ex["reglages"].get("enregistrements", "un par document").lower()
    if enr not in commun.ENREGISTREMENTS:
        c.manque(F, "Réglages", f"enregistrements : « {enr} » inconnu",
                 "Chaque document donne-t-il un seul enregistrement ou plusieurs (par exemple une ligne par article) ?")
    if not ex["champs"]:
        c.manque(F, "Champs", "aucun champ dans le tableau", "Quels champs faut-il extraire ?")
    noms = set()
    for ch in ex["champs"]:
        nom = ch.get("nom", "")
        if not re.fullmatch(r"[a-z][a-z0-9_]*", nom):
            c.manque(F, f"champ {nom or '?'}", "nom invalide (minuscules, chiffres, _)", f"Quel nom technique pour le champ « {nom} » ?")
        if nom in noms:
            c.manque(F, f"champ {nom}", "nom en double", f"Le champ {nom} apparaît deux fois : lequel garder ?")
        noms.add(nom)
        if not ch.get("definition"):
            c.manque(F, f"champ {nom}", "définition vide", f"Que représente le champ {nom} ?")
        if ch.get("type", "").lower() not in commun.TYPES:
            c.manque(F, f"champ {nom}", f"type « {ch.get('type', '')} » inconnu",
                     f"Quel type pour {nom} : {', '.join(commun.TYPES)} ?")
        pr = str(ch.get("precision", "")).strip()
        if pr and not pr.isdigit():
            c.manque(F, f"champ {nom}", "précision invalide", f"Combien de décimales pour {nom} ?")
        if ch.get("critique", "").strip().lower() not in ("", "oui", "non"):
            c.manque(F, f"champ {nom}", "critique : oui ou non", f"Le champ {nom} est-il critique ?")
        if not ch.get("consigne_sortie"):
            c.manque(F, f"champ {nom}", "consigne de sortie vide",
                     f"Sous quelle forme écrire {nom} (format, unité, liste de valeurs permises) ?")
    # cohérence avec les réponses attendues
    rep = commun.chemin_projet(projet, (conf.get("documents") or {}).get("reponses"))
    exemples = list(commun.lister_reponses(rep).values())[:5]
    for p in exemples:
        try:
            v = json.loads(p.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            c.manque("réponses attendues", p.name, "JSON illisible", f"Le fichier {p.name} est illisible : peut-il être corrigé ?")
            continue
        objets = v if isinstance(v, list) else [v]
        if commun.plusieurs_par_document(ex) != isinstance(v, list):
            c.manque(F, "Réglages", f"{p.name} : forme incompatible avec « {enr} »",
                     "Les réponses attendues sont-elles un objet par document, ou une liste d'objets ?")
            break
        cles = set().union(*(o.keys() for o in objets if isinstance(o, dict))) if objets else set()
        if noms and cles and cles != noms:
            c.manque(F, "Champs", f"{p.name} : clés {sorted(cles ^ noms)} présentes d'un seul côté",
                     "Les champs du tableau doivent porter les mêmes noms que les clés des réponses attendues : "
                     "lesquels corriger ?")
            break
    return ex


def resumer(projet: Path, conf: dict, ex: dict, sortie: Path) -> str:
    doc, imp, intd = conf.get("documents") or {}, conf.get("impose") or {}, conf.get("interdit") or {}
    m, prod, a = conf.get("modeles") or {}, conf.get("production") or {}, conf.get("arret") or {}
    liste = lambda v: ", ".join(map(str, v)) if v else "rien"  # noqa: E731
    lignes = [
        "RÈGLES DE L'ESSAI (configuration.yaml l'emporte sur toute consigne)",
        f"- Documents : {doc.get('entrainement')} ; réponses : {doc.get('reponses')} ; test : {doc.get('test') or 'aucun'}",
        f"- Jeux préparés : {sortie / 'jeux' / 'entrainement'} et {sortie / 'jeux' / 'validation'}",
        f"- Imposé : paquets {liste(imp.get('paquets'))} ; outils {liste([o['nom'] for o in imp.get('outils') or []])}",
        f"- Interdit : paquets {liste(intd.get('paquets'))} ; sites {liste(intd.get('sites'))}"
        + (" ; aucun document envoyé hors du poste" if commun.oui(intd.get("donnees_hors_poste", "non")) else ""),
        "- Tout le reste est libre.",
        f"- Modèles locaux : {'permis' if commun.oui(m.get('locaux_permis', 'non')) else 'non permis'}",
    ]
    for d in m.get("distants") or []:
        lignes.append(f"- Modèle {d.get('nom')} ({d.get('modele')}, {d.get('adresse')}, clé dans ${d.get('variable_cle')}) : "
                      f"construction {'oui' if commun.oui(d.get('construction')) else 'non'}, "
                      f"dans le programme livré {'oui' if commun.oui(d.get('programme')) else 'non'}")
    if prod:
        lignes.append("- Production : " + " ; ".join(f"{k} = {v}" for k, v in prod.items()))
    lignes.append(f"- Arrêt au premier atteint : durée {a.get('duree_heures')} h, budget {a.get('budget_dollars')} $, "
                  f"objectif {a.get('objectif')} ({a.get('mesure', 'documents')}), "
                  f"{a.get('essais_sans_progres')} essais sans progrès ; livrer avant {a.get('livrer_avant')}")
    lignes.append(f"- Champs ({ex['reglages'].get('enregistrements', 'un par document')}) : "
                  + ", ".join(ch["nom"] for ch in ex["champs"]))
    return "\n".join(lignes)


def lier(dossier: Path, docs: dict[str, Path], ids: list[str]) -> None:
    if dossier.exists():
        for p in dossier.iterdir():
            if p.is_symlink():
                p.unlink()
    dossier.mkdir(parents=True, exist_ok=True)
    for i in ids:
        (dossier / docs[i].name).symlink_to(docs[i])


def preparer(projet: Path, conf: dict, c: Constat) -> Path:
    doc = conf["documents"]
    sortie = commun.dossier_sortie(projet, conf)
    ext = doc["extensions"]
    entr = commun.lister_documents(commun.chemin_projet(projet, doc["entrainement"]), ext)
    reps = commun.lister_reponses(commun.chemin_projet(projet, doc["reponses"]))
    sans = sorted(set(entr) - set(reps))
    if sans:
        c.avertir(f"{len(sans)} document(s) d'entraînement sans réponse attendue, écartés des jeux : {', '.join(sans[:5])}")
    ids = sorted(set(entr) & set(reps))
    if doc.get("validation") not in (None, ""):
        val_docs = commun.lister_documents(commun.chemin_projet(projet, doc["validation"]), ext)
        validation = sorted(set(val_docs) & set(reps))
        entrainement = ids
        docs = {**entr, **val_docs}
    else:
        entrainement, validation = commun.decouper(ids, doc.get("part_validation", 0.2))
        docs = entr
    lier(sortie / "jeux" / "entrainement", docs, entrainement)
    lier(sortie / "jeux" / "validation", docs, validation)
    (sortie / "essais").mkdir(parents=True, exist_ok=True)
    test = commun.chemin_projet(projet, doc.get("test"))
    empreinte = commun.empreinte_dossier(test)
    etat = commun.charger_etat(sortie)
    if etat is None:
        depense, origine = mesurer_depense(conf, projet)
        etat = {"debut": commun.maintenant(), "depense_initiale": depense, "mesure_depense": origine,
                "empreinte_test": empreinte, "essais": [], "test": None}
        commun.ecrire_etat(sortie, etat)
        if depense is None:
            c.avertir(f"dépense de départ non mesurée ({origine})")
    elif etat.get("empreinte_test") != empreinte:
        c.avertir("le dossier de test a changé depuis le début de l'essai")
    c.avertir(f"jeux : {len(entrainement)} documents d'entraînement, {len(validation)} de validation")
    return sortie


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--projet")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    projet = commun.trouver_projet(a.projet)
    c = Constat()
    conf, ex = {}, None
    if not (projet / "configuration.yaml").exists():
        c.manque("configuration.yaml", "-", f"fichier absent de {projet}",
                 "Copier le modèle configuration.yaml dans le projet (scripts/installer.py le fait) : on le remplit ensemble ?")
    else:
        try:
            conf = commun.charger_configuration(projet)
        except Exception as e:
            c.manque("configuration.yaml", "-", f"illisible : {e}", "Le fichier est mal formé à cet endroit : comment le corriger ?")
        else:
            verifier_configuration(projet, conf, c)
    ex = verifier_extraction(projet, conf, c)
    resume, sortie = None, None
    if not c.problemes:
        sortie = preparer(projet, conf, c)
        resume = resumer(projet, conf, ex, sortie)
    if a.json:
        print(json.dumps({"valide": not c.problemes, "problemes": c.problemes,
                          "avertissements": c.avertissements, "resume": resume}, ensure_ascii=False, indent=2))
    elif c.problemes:
        print(f"CONFIGURATION INCOMPLÈTE : {len(c.problemes)} point(s). Poser les questions une par une, "
              "écrire chaque réponse dans le fichier indiqué, puis relancer ce script.\n")
        for i, p in enumerate(c.problemes, 1):
            print(f"{i}. [{p['fichier']} / {p['cle']}] {p['probleme']}\n   Question : {p['question']}")
        for w in c.avertissements:
            print(f"Avertissement : {w}")
    else:
        print("CONFIGURATION VALIDE\n")
        print(resume)
        for w in c.avertissements:
            print(f"Note : {w}")
    return 0 if not c.problemes else 1


if __name__ == "__main__":
    sys.exit(main())
