# /// script
# requires-python = ">=3.12"
# dependencies = ["pyyaml"]
# ///
"""Lance le programme sur un jeu, compare ses JSON aux réponses attendues et enregistre l'essai.

Usage :
  uv run evaluer.py --jeu validation --note "ce qui a changé"     essai numéroté, programme lancé
  uv run evaluer.py --jeu entrainement --sans-enregistrer         mesure rapide, rien d'enregistré
  uv run evaluer.py --jeu test --note "version livrée"            évaluation finale, une seule fois
  uv run evaluer.py --jeu validation --predictions DOSSIER        JSON déjà produits, sans lancer

Le programme est lancé depuis sortie/programme par la commande
  uv run extraire.py <dossier des documents> <dossier des JSON>
avec un délai maximal tiré de production.secondes_par_document. Si aucun modèle distant n'est
permis dans le programme livré, les variables de clé des modèles sont retirées de son environnement.

Enregistrement d'un essai : sortie/essais/essai-NN/ (score.json, erreurs.csv, note.md, predictions/),
une ligne dans sortie/journal.md, l'essai dans sortie/etat.json avec la version de la recette et le
commit du programme. Évaluation sur le test : sortie/resultat-test.json ; un second passage est refusé.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import commun  # noqa: E402


# ---------------------------------------------------------------- notation

def _valeur(v) -> str:
    """Valeur lisible dans erreurs.csv : texte tel quel, le reste en JSON (null, nombres)."""
    return v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)


def _champs_justes(obtenu: dict, attendu: dict, champs: list[dict]) -> dict[str, bool]:
    return {ch["nom"]: commun.comparer(obtenu.get(ch["nom"]) if isinstance(obtenu, dict) else None,
                                       attendu.get(ch["nom"]), ch) for ch in champs}


def _apparier(obtenus: list, attendus: list, champs: list[dict]) -> list[tuple[int, int | None]]:
    """Appariement glouton des enregistrements : les paires avec le plus de champs justes d'abord."""
    paires = sorted(((sum(_champs_justes(o, a, champs).values()), i, j)
                     for i, a in enumerate(attendus) for j, o in enumerate(obtenus)), reverse=True)
    pris_a, pris_o, res = set(), set(), []
    for _, i, j in paires:
        if i not in pris_a and j not in pris_o:
            pris_a.add(i), pris_o.add(j)
            res.append((i, j))
    res += [(i, None) for i in range(len(attendus)) if i not in pris_a]
    return sorted(res)


def noter(predictions: Path, reponses: dict[str, Path], ids: list[str], champs: list[dict],
          plusieurs: bool) -> tuple[dict, list[list]]:
    critiques = [ch["nom"] for ch in champs if commun.oui(ch.get("critique", "non"))]
    par_champ = {ch["nom"]: [0, 0] for ch in champs}
    erreurs, docs_ok, docs_crit_ok, json_invalides, en_trop = [], 0, 0, 0, 0
    for i in ids:
        attendu = json.loads(reponses[i].read_text(encoding="utf-8"))
        p = predictions / f"{i}.json"
        try:
            obtenu = json.loads(p.read_text(encoding="utf-8")) if p.is_file() and not p.is_symlink() else None
        except (json.JSONDecodeError, UnicodeDecodeError):
            obtenu = None
        attendus = attendu if plusieurs else [attendu]
        forme_ok = isinstance(obtenu, list) if plusieurs else isinstance(obtenu, dict)
        if not forme_ok:
            json_invalides += 1
        obtenus = (obtenu if plusieurs else [obtenu]) if forme_ok else []
        paires = _apparier(obtenus, attendus, champs)
        n_trop = max(0, len(obtenus) - len(attendus))
        en_trop += n_trop
        doc_ok, crit_ok = n_trop == 0, n_trop == 0
        for k, j in paires:
            o = obtenus[j] if j is not None else {}
            justes = _champs_justes(o, attendus[k], champs)
            for nom, ok in justes.items():
                par_champ[nom][0] += ok
                par_champ[nom][1] += 1
                if not ok:
                    doc_ok = False
                    crit_ok = crit_ok and nom not in critiques
                    erreurs.append([i, k + 1 if plusieurs else "", nom, _valeur(attendus[k].get(nom)),
                                    "(absent)" if j is None or nom not in o else _valeur(o.get(nom))])
        docs_ok += doc_ok
        docs_crit_ok += crit_ok
    n = len(ids)
    total = sum(b for _, b in par_champ.values())
    score = {
        "documents": n,
        "documents_parfaits": round(docs_ok / n, 4) if n else None,
        "champs_justes": round(sum(a for a, _ in par_champ.values()) / total, 4) if total else None,
        "documents_critiques_parfaits": round(docs_crit_ok / n, 4) if n else None,
        "json_absents_ou_invalides": json_invalides,
        "par_champ": {k: round(a / b, 4) if b else None for k, (a, b) in par_champ.items()},
    }
    if plusieurs:
        score["enregistrements_en_trop"] = en_trop
    return score, erreurs


def score_principal(score: dict, mesure: str) -> float:
    return {"documents": score["documents_parfaits"], "champs": score["champs_justes"],
            "critiques": score["documents_critiques_parfaits"]}[mesure] or 0.0


# ---------------------------------------------------------------- lancement du programme

def lancer(programme: Path, entree: Path, sortie_json: Path, conf: dict, n_docs: int) -> tuple[int, float, str]:
    prod = conf.get("production") or {}
    s_doc = prod.get("secondes_par_document")
    delai = max(120.0, 1.5 * s_doc * n_docs) if commun.est_nombre(s_doc) else None
    env = dict(os.environ)
    distants = (conf.get("modeles") or {}).get("distants") or []
    if not any(commun.oui(d.get("programme")) for d in distants):
        for d in distants:
            env.pop(str(d.get("variable_cle")), None)
        for c in ("variable_cle",):
            env.pop(str((conf.get("consommation") or {}).get(c)), None)
    sortie_json.mkdir(parents=True, exist_ok=True)
    debut = time.monotonic()
    try:
        r = subprocess.run(["uv", "run", "extraire.py", str(entree), str(sortie_json)], cwd=programme, env=env,
                           capture_output=True, text=True, timeout=delai)
        code, erreur = r.returncode, r.stderr[-2000:]
    except subprocess.TimeoutExpired:
        code, erreur = -1, f"délai dépassé ({delai:.0f} s)"
    return code, time.monotonic() - debut, erreur


# ---------------------------------------------------------------- enregistrement

def enregistrer_essai(sortie: Path, etat: dict, jeu: str, score: dict, principal: float, erreurs: list,
                      predictions: Path, note: str, duree_doc: float | None, programme: Path) -> int:
    numero = 1 + max((e["numero"] for e in etat["essais"]), default=0)
    dossier = sortie / "essais" / f"essai-{numero:02d}"
    dossier.mkdir(parents=True, exist_ok=True)
    if predictions.resolve() != (dossier / "predictions").resolve():
        shutil.copytree(predictions, dossier / "predictions", dirs_exist_ok=True)
    recette = commun.version_recette(sortie)
    commit = commun.commit_programme(programme)
    (dossier / "score.json").write_text(json.dumps({**score, "score": principal}, ensure_ascii=False, indent=2),
                                        encoding="utf-8")
    with open(dossier / "erreurs.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["document", "enregistrement", "champ", "attendu", "obtenu"])
        w.writerows(erreurs)
    (dossier / "note.md").write_text(f"# Essai {numero}\n\nJeu : {jeu}\n\nRecette : {recette}\n\n"
                                     f"Programme : {commit or 'non versionné'}\n\nChangement : {note}\n", encoding="utf-8")
    etat["essais"].append({"numero": numero, "date": commun.maintenant(), "jeu": jeu, "score": principal,
                           "champs_justes": score["champs_justes"], "secondes_par_document": duree_doc,
                           "recette": recette, "commit": commit, "note": note})
    commun.ecrire_etat(sortie, etat)
    commun.ajouter_journal(sortie, [numero, commun.maintenant()[:16].replace("T", " "), jeu, commun.pourcent(principal),
                                    commun.pourcent(score["champs_justes"]),
                                    "-" if duree_doc is None else f"{duree_doc:.2f}", recette, note])
    return numero


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--jeu", required=True, choices=("entrainement", "validation", "test"))
    ap.add_argument("--note", default="", help="ce qui a changé depuis l'essai précédent")
    ap.add_argument("--predictions", help="dossier de JSON déjà produits (le programme n'est pas lancé)")
    ap.add_argument("--sans-enregistrer", action="store_true", help="mesure seule, sans essai numéroté")
    ap.add_argument("--projet")
    a = ap.parse_args()

    projet = commun.trouver_projet(a.projet)
    conf = commun.charger_configuration(projet)
    ex = commun.lire_extraction(projet)
    sortie = commun.dossier_sortie(projet, conf)
    etat = commun.charger_etat(sortie)
    if etat is None:
        sys.exit("Aucun état : lancer d'abord verifier_configuration.py.")
    doc = conf["documents"]
    ext = doc["extensions"]
    programme = sortie / "programme"

    if a.jeu == "test":
        if etat.get("test"):
            sys.exit(f"Évaluation sur le test déjà faite le {etat['test']['date']} : un second passage est refusé.")
        dossier_docs = commun.chemin_projet(projet, doc.get("test"))
        if not dossier_docs:
            sys.exit("Aucun jeu de test dans configuration.yaml (documents.test).")
        if commun.empreinte_dossier(dossier_docs) != etat.get("empreinte_test"):
            print("Attention : le dossier de test a changé depuis le début de l'essai.")
        reponses = commun.lister_reponses(commun.chemin_projet(projet, doc.get("reponses_test") or doc["reponses"]))
    else:
        dossier_docs = sortie / "jeux" / a.jeu
        reponses = commun.lister_reponses(commun.chemin_projet(projet, doc["reponses"]))
    ids = sorted(set(commun.lister_documents(dossier_docs, ext)) & set(reponses))
    if not ids:
        sys.exit(f"Aucun document avec réponse attendue dans {dossier_docs}.")

    duree_doc, code, erreur = None, 0, ""
    tmp = None
    if a.predictions:
        predictions = Path(a.predictions).resolve()
    else:
        if not (programme / "extraire.py").exists():
            sys.exit(f"{programme / 'extraire.py'} introuvable : copier le squelette modeles/programme/ dans sortie/programme/.")
        tmp = Path(tempfile.mkdtemp(prefix="evaluer-"))
        predictions = tmp / "predictions"
        code, duree, erreur = lancer(programme, dossier_docs, predictions, conf, len(ids))
        duree_doc = duree / len(ids)

    score, erreurs = noter(predictions, reponses, ids, ex["champs"], commun.plusieurs_par_document(ex))
    mesure = str((conf.get("arret") or {}).get("mesure", "documents"))
    principal = score_principal(score, mesure)

    print(f"Jeu {a.jeu} : {len(ids)} documents ; score ({mesure}) {commun.pourcent(principal)}")
    print(f"Documents parfaits {commun.pourcent(score['documents_parfaits'])} ; champs justes "
          f"{commun.pourcent(score['champs_justes'])} ; documents parfaits sur les champs critiques "
          f"{commun.pourcent(score['documents_critiques_parfaits'])} ; JSON absents ou invalides "
          f"{score['json_absents_ou_invalides']}")
    faibles = sorted(score["par_champ"].items(), key=lambda kv: kv[1] if kv[1] is not None else 2)[:5]
    print("Champs les plus faibles : " + ", ".join(f"{k} {commun.pourcent(v)}" for k, v in faibles))
    if duree_doc is not None:
        limite = (conf.get("production") or {}).get("secondes_par_document")
        print(f"Durée : {duree_doc:.2f} s par document" + (f" (limite de production {limite} s)" if limite else ""))
        if commun.est_nombre(limite) and duree_doc > limite:
            print("ÉCART : plus lent que la limite de production.")
    if code != 0:
        print(f"Le programme a terminé avec le code {code}. Fin de sa sortie d'erreur :\n{erreur}")

    if a.jeu == "test":
        res = {"date": commun.maintenant(), "score": principal, "mesure": mesure, **score,
               "secondes_par_document": duree_doc, "recette": commun.version_recette(sortie),
               "commit": commun.commit_programme(programme), "note": a.note}
        (sortie / "resultat-test.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        etat["test"] = {"date": res["date"], "score": principal}
        commun.ecrire_etat(sortie, etat)
        commun.ajouter_journal(sortie, ["test", res["date"][:16].replace("T", " "), "test", commun.pourcent(principal),
                                        commun.pourcent(score["champs_justes"]),
                                        "-" if duree_doc is None else f"{duree_doc:.2f}", res["recette"], a.note])
        print("Évaluation finale enregistrée dans resultat-test.json.")
    elif not a.sans_enregistrer:
        n = enregistrer_essai(sortie, etat, a.jeu, score, principal, erreurs, predictions, a.note, duree_doc, programme)
        meilleur = max((e for e in etat["essais"] if e["jeu"] == "validation"), key=lambda e: e["score"], default=None)
        print(f"Essai {n} enregistré dans {sortie / 'essais' / f'essai-{n:02d}'} (erreurs.csv : détail champ par champ).")
        if meilleur:
            print(f"Meilleur essai en validation : {meilleur['numero']} ({commun.pourcent(meilleur['score'])}, "
                  f"commit {meilleur['commit']}).")
    if tmp:
        shutil.rmtree(tmp, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
