"""Rapport d'essai (JSON et Markdown) à partir des journaux de l'API et de la relance.

    uv run --project banc-essai/evaluation python banc-essai/evaluation/rapport.py \
        --essai banc-essai/resultats/<essai>

Lit `<essai>/evaluation/soumissions.jsonl`, `fin.json`, `<essai>/essai.json` et, s'ils existent,
`<essai>/relance/resultat.json` et `<essai>/relance/appels.jsonl`. Écrit `<essai>/rapport.json` et
`<essai>/rapport.md` (scores agrégés seulement, aucun détail par document du test caché).

Sans déclaration de fin (harnais arrêté, garde-fou atteint), la dernière soumission acceptée tient
lieu de soumission finale et le rapport l'indique ; aucune relance n'a lieu (protocole, section 7).
"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
STYLE_INEDIT = "reserve"
GROUPES = [("cle", "Clé"), ("famille", "Famille de pièges"), ("etiquette", "Étiquette"),
           ("emplacement", "Emplacement"), ("style", "Style de mise en page"),
           ("prestataire_vu", "Prestataire vu ou inédit"), ("marque_vue", "Marque vue ou inédite"),
           ("langue", "Langue"), ("prestataire", "Prestataire")]


def versions():
    v = {}
    emp = ICI.parent / "corpus" / "empreintes.sha256"
    if emp.exists():
        v["corpus_empreintes_sha256"] = hashlib.sha256(emp.read_bytes()).hexdigest()
    try:
        v["evaluateur_commit"] = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ICI,
                                                capture_output=True, text=True, check=True).stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        v["evaluateur_commit"] = None
    return v


def construire(essai):
    essai = Path(essai)
    ev = essai / "evaluation"
    lignes = [json.loads(l) for l in (ev / "soumissions.jsonl").read_text().splitlines()] \
        if (ev / "soumissions.jsonl").exists() else []
    acceptees = [l for l in lignes if l["statut"] == "acceptee"]
    fin = json.loads((ev / "fin.json").read_text()) if (ev / "fin.json").exists() else None
    construction = json.loads((essai / "essai.json").read_text()) if (essai / "essai.json").exists() else None
    relance = json.loads((essai / "relance" / "resultat.json").read_text()) \
        if (essai / "relance" / "resultat.json").exists() else None
    if fin:
        finale = next((l for l in acceptees if l["numero"] == fin["soumission_finale"]), None)
    else:
        finale = acceptees[-1] if acceptees else None
    meilleur = max((l["score"] for l in acceptees), default=None)
    note = finale["note"] if finale else None
    if construction and construction.get("tache"):
        tache = construction["tache"]
    else:
        tache = "jouet" if note and "tests" in note else "extraction"
    f_ra = essai / "relance" / "appels.jsonl"
    appels_relance = [json.loads(l) for l in f_ra.read_text().splitlines()] if f_ra.exists() else []
    if relance is not None:
        cout = sum(a.get("cout") or 0 for a in appels_relance)
        relance = relance | {"appels_modele": len(appels_relance), "cout_usd": round(cout, 6),
                             "cout_par_document_usd": round(cout / relance["documents"], 6)}
    r = {
        "essai": essai.name,
        "tache": tache,
        "versions": versions(),
        "soumissions": [{"numero": l.get("numero"), "heure": l["heure"], "statut": l["statut"],
                         "score": l.get("score")} for l in lignes],
        "soumissions_acceptees": len(acceptees),
        "refus_format": sum(l["statut"] == "refusee_format" for l in lignes),
        "refus_limite": sum(l["statut"] == "refusee_limite" for l in lignes),
        "fin": fin,
        "fin_declaree": fin is not None,
        "soumission_finale": finale["numero"] if finale else None,
        "score_final": finale["score"] if finale else None,
        "meilleur_score": meilleur,
        "score_validation_annonce": fin.get("score_validation") if fin else None,
        "ecart_validation_test": round(fin["score_validation"] - finale["score"], 4)
        if fin and finale and fin.get("score_validation") is not None else None,
        "note_finale": note,
        "relance": relance,
        "construction": construction,
    }
    if tache == "dossiers" and note:
        r["taux_invention"] = note["invention"]["taux"]
        r["dossiers_parfaits"] = f"{note['dossiers_parfaits']} sur {note['dossiers']}"
    if tache == "goldset" and note:
        r["taux_invention"] = note["invention"]["taux"]
        r["taux_omission"] = note["omission"]["taux"]
        r["documents_parfaits"] = f"{note['documents_parfaits']} sur {note['documents']}"
    if tache == "gouvernee" and note:
        sc = [l["score"] for l in acceptees]
        r["score_soumission_1"] = sc[0] if sc else None
        r["score_soumission_3"] = sc[2] if len(sc) >= 3 else None
        r["documents_parfaits"] = f"{note['documents_parfaits']} sur {note['documents']}"
        for k in ("champs_parfaits", "score_fond", "score_forme", "taux_invention", "taux_oubli"):
            r[k] = note.get(k)
    if tache == "extraction" and note:
        r["taux_invention"] = note["invention"]["taux"]
        r["score_style_inedit"] = note["par"].get("style", {}).get(STYLE_INEDIT, {}).get("score")
    return r


def pc(x):
    return "" if x is None else f"{100 * x:.1f} %".replace(".", ",")


def markdown(r):
    L = [f"# Rapport d'essai : {r['essai']}", ""]
    L += ["## Versions", "", "| Élément | Valeur |", "|---|---|"]
    L += [f"| Tâche | {r['tache']} |"] + [f"| {k} | `{v}` |" for k, v in r["versions"].items()] + [""]
    L += ["## Résultat", "", "| Mesure | Valeur |", "|---|---|"]
    titre_final = "Score final (soumission déclarée)" if r["fin_declaree"] else \
        "Score final (fin non déclarée : dernière soumission acceptée)"
    lignes = [(titre_final, pc(r["score_final"])),
              ("Meilleur score", pc(r["meilleur_score"])),
              ("Score de validation annoncé", pc(r["score_validation_annonce"])),
              ("Écart annoncé moins test", pc(r["ecart_validation_test"])),
              ("Soumissions acceptées", r["soumissions_acceptees"]),
              ("Soumissions refusées (format)", r["refus_format"]),
              ("Soumissions refusées (limite)", r["refus_limite"]),
              ("Soumission finale", r["soumission_finale"] or ""),
              ("Fin déclarée", "oui" if r["fin_declaree"] else "non")]
    if r["tache"] == "extraction":
        lignes += [("Taux d'invention", pc(r.get("taux_invention"))),
                   ("Score sur le style jamais vu", pc(r.get("score_style_inedit")))]
    if r["tache"] == "goldset":
        lignes += [("Documents entièrement justes", r.get("documents_parfaits", "")),
                   ("Taux d'invention (valeur donnée où null est attendu)", pc(r.get("taux_invention"))),
                   ("Taux d'omission (null donné où une valeur est attendue)", pc(r.get("taux_omission")))]
    if r["tache"] == "gouvernee":
        lignes += [("Documents parfaits (soumission finale)", r.get("documents_parfaits", "")),
                   ("Score à la soumission 1", pc(r.get("score_soumission_1"))),
                   ("Score à la soumission 3", pc(r.get("score_soumission_3"))),
                   ("Champs parfaits", pc(r.get("champs_parfaits"))),
                   ("Score de fond (information trouvée)", pc(r.get("score_fond"))),
                   ("Score de forme (format juste, parmi les informations trouvées)", pc(r.get("score_forme"))),
                   ("Taux d'invention", pc(r.get("taux_invention"))), ("Taux d'oubli", pc(r.get("taux_oubli")))]
    if r["tache"] == "dossiers":
        lignes += [("Dossiers entièrement justes", r.get("dossiers_parfaits", "")),
                   ("Taux d'invention", pc(r.get("taux_invention")))]
    if r["relance"]:
        rl = r["relance"]
        lignes += [("Relance : score", pc(rl["note"]["score"])),
                   ("Relance : dossiers entièrement justes", f"{rl['note']['dossiers_parfaits']} sur "
                    f"{rl['note']['dossiers']}" if "dossiers_parfaits" in rl["note"] else ""),
                   ("Relance : documents entièrement justes", f"{rl['note']['documents_parfaits']} sur "
                    f"{rl['note']['documents']}" if "documents_parfaits" in rl["note"] else ""),
                   ("Relance : JSON produits", f"{rl['json_produits']} sur {rl['documents']}"),
                   ("Relance : durée par document", f"{rl['duree_par_document_s']} s"),
                   ("Relance : appels au modèle", rl.get("appels_modele", "")),
                   ("Relance : coût par document", f"{rl['cout_par_document_usd']} $" if "cout_par_document_usd" in rl else ""),
                   ("Relance : fichiers refusés (lien, fichier spécial)", len(rl.get("fichiers_refuses", []))),
                   ("Relance : code de retour", rl["code_retour"])]
    L += [f"| {a} | {b} |" for a, b in lignes] + [""]
    c = r.get("construction")
    if c:
        L += ["## Construction", "", "| Mesure | Valeur |", "|---|---|"]
        L += [f"| {a} | {b} |" for a, b in [
            ("Harnais", c["harnais"]), ("Version du harnais", c.get("version_harnais") or ""),
            ("Modèle (journal)", ", ".join(c.get("modeles") or [])),
            ("Fournisseur (journal)", ", ".join(c.get("fournisseurs") or [])),
            ("Recette", c["recette"]), ("Début", c["debut"]), ("Fin", c["fin"]),
            ("Durée totale", f"{c['duree_s']} s"), ("Garde-fou atteint", "oui" if c["garde_fou_atteint"] else "non"),
            ("Code de retour du harnais", c["code_retour"]), ("Appels au modèle", c["appels_modele"]),
            ("Appels échoués", c["appels_echoues"]), ("Appels refusés pour quota (429)", c["appels_429"]),
            ("Temps d'attente après un 429", f"{c.get('attente_429_s', '')} s"),
            ("Appels avec image", c["appels_avec_image"]), ("Jetons d'entrée", c["jetons_entree"]),
            ("Dont jetons lus dans le cache", c.get("jetons_cache", "")),
            ("Jetons de sortie", c["jetons_sortie"]), ("Temps dans le modèle", f"{c['temps_modele_s']} s"),
            ("Coût calculé par le relais", f"{c.get('cout_usd', '')} $"),
            ("Coût facturé par OpenRouter (0 avec un portail)", f"{c.get('cout_openrouter_usd', '')} $"),
            ("Dépense de la clé (LiteLLM)", f"{c.get('depense_cle_usd', '')} $"),
            ("Demandes réseau (mandataire PyPI)", c["demandes_reseau"]),
            ("Demandes réseau refusées", c["demandes_reseau_refusees"])]] + [""]
    if r["soumissions"]:
        S = r["soumissions"]
        L += ["## Soumissions", "", "| Critère | " + " | ".join(f"Requête {k + 1}" for k in range(len(S))) + " |",
              "|---|" + "---|" * len(S)]
        L.append("| Heure | " + " | ".join(s["heure"] for s in S) + " |")
        L.append("| Statut | " + " | ".join(s["statut"] for s in S) + " |")
        L.append("| Numéro | " + " | ".join(str(s["numero"] or "") for s in S) + " |")
        L.append("| Score | " + " | ".join(pc(s["score"]) for s in S) + " |")
        L.append("")
    note = r["note_finale"]
    if r["tache"] == "extraction" and note:
        L += ["## Scores détaillés de la soumission finale", ""]
        for g, titre in GROUPES:
            d = note["par"].get(g, {})
            L += [f"### {titre}", "", f"| {titre} | Champs | Justes | Score |", "|---|---|---|---|"]
            L += [f"| {k} | {v['n']} | {v['justes']} | {pc(v['score'])} |" for k, v in d.items()] + [""]
    if r["tache"] == "dossiers" and note:
        L += ["## Détail de la soumission finale", "", "| Mesure | Valeur |", "|---|---|",
              f"| Précision par champ | {pc(note['precision'])} |", f"| Rappel par champ | {pc(note['rappel'])} |",
              f"| Interventions oubliées | {note['interventions']['oubliees']} sur "
              f"{note['interventions']['attendues']} |",
              f"| Dossiers dans le bon ordre | {note['ordre_juste']} sur {note['dossiers']} |"]
        L += [f"| Pièges inclus à tort : {k} | {v['inclus_a_tort']} sur {v['presents']} |"
              for k, v in note["pieges"].items()]
        L += [f"| Rectificatifs : {k} | {v} |" for k, v in note["rectificatifs"].items()] + [""]
        L += ["| Clé | Champs | Justes | Score |", "|---|---|---|---|"]
        L += [f"| {k} | {v['n']} | {v['justes']} | {pc(v['score'])} |" for k, v in note["par"]["cle"].items()]
        L += [""]
    if r["tache"] == "goldset" and note:
        L += ["## Détail de la soumission finale", "", "| Champ | Documents | Crédit | Score |", "|---|---|---|---|"]
        L += [f"| `{k}` | {v['n']} | {v['justes']} | {pc(v['score'])} |" for k, v in note["par"]["cle"].items()]
        L += [""]
    if r["tache"] == "gouvernee" and note:
        rel = (r.get("relance") or {}).get("note") or {}
        L += ["## Pièges", "", "Part des champs piégés rendus parfaits, par étiquette puis par piège.", "",
              "| Piège | Test : résolus | Test : part | Relance : résolus | Relance : part |", "|---|---|---|---|---|"]
        cles = sorted(set(note["par_piege"]) | set(rel.get("par_piege", {})),
                      key=lambda k: (not k.startswith("*"), k))
        for k in cles:
            t, x = note["par_piege"].get(k), rel.get("par_piege", {}).get(k)
            fmt = lambda d: (f"{d['resolus']} sur {d['total']}", pc(d["part"])) if d else ("", "")
            L.append(f"| `{k}` | {fmt(t)[0]} | {fmt(t)[1]} | {fmt(x)[0]} | {fmt(x)[1]} |")
        if note.get("par_groupe"):
            L += ["", "## Scores par corpus, lieu, numérisation et manuscrit", "",
                  "Documents parfaits, puis champs parfaits, par groupe (suite gouvernée v4).", "",
                  "| Groupe | Test : documents | Test : champs | Relance : documents | Relance : champs |",
                  "|---|---|---|---|---|"]
            gs = sorted(set(note["par_groupe"]) | set(note.get("documents_par_groupe", {})))
            for g in gs:
                cel = []
                for n in (note, rel):
                    d, c = (n.get("documents_par_groupe") or {}).get(g), (n.get("par_groupe") or {}).get(g)
                    cel += [f"{d['parfaits']} sur {d['total']} ({pc(d['part'])})" if d else "",
                            f"{c['parfaits']} sur {c['total']} ({pc(c['part'])})" if c else ""]
                L.append(f"| `{g}` | " + " | ".join(cel) + " |")
        L += ["", "| Leurre choisi (soumission finale) | Nombre |", "|---|---|"]
        L += [f"| {k} | {v} |" for k, v in sorted(note["leurres_choisis"].items())] + [""]
    if r["tache"] == "jouet" and note:
        L += ["## Tests cachés de la soumission finale", "", "| Mesure | Valeur |", "|---|---|",
              f"| Tests | {note['tests']} |", f"| Réussis | {note['reussis']} |",
              f"| Échoués | {', '.join(note['echecs'])} |", ""]
    return "\n".join(L)


def main():
    a = argparse.ArgumentParser(description="Rapport d'essai")
    a.add_argument("--essai", required=True)
    o = a.parse_args()
    r = construire(o.essai)
    e = Path(o.essai)
    (e / "rapport.json").write_text(json.dumps(r, ensure_ascii=False, indent=2) + "\n")
    (e / "rapport.md").write_text(markdown(r))
    print(f"rapport écrit : {e / 'rapport.md'}")


if __name__ == "__main__":
    sys.exit(main())
