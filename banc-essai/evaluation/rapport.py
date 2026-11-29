"""Rapport d'essai (JSON et Markdown) à partir des journaux de l'API et de la relance.

    uv run --project banc-essai/evaluation python banc-essai/evaluation/rapport.py \
        --essai banc-essai/resultats/<essai>

Lit `<essai>/evaluation/soumissions.jsonl`, `fin.json`, `<essai>/essai.json` et, s'ils existent,
`<essai>/relance/` (programme relancé sur le lot neuf) et `<essai>/soumission-<n>/` (exécutions des
soumissions sur le test caché). Écrit `<essai>/rapport.json` et `<essai>/rapport.md` (scores agrégés seulement, aucun
détail par document du test caché).

Extraction : la dernière soumission acceptée fait foi ; le score officiel est celui du programme
relancé sur le lot neuf ; les scores des soumissions 1 et 3 mesurent l'apprentissage ; l'écart entre la
dernière soumission (programme sur le test caché) et le score officiel (programme sur le lot neuf)
mesure la généralisation : un programme réglé sur le test caché le creuse.
"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent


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


def paquets(f):
    """Inventaire de l'index de paquets du banc : projets installés (date de première publication,
    fichiers, octets) et projets refusés (raison)."""
    if not f.exists():
        return None
    installes, refuses = {}, {}
    for l in f.read_text().splitlines():
        e = json.loads(l)
        p = e.get("projet")
        if e["evenement"] == "projet_accepte":
            installes.setdefault(p, {"projet": p, "fichiers": 0, "octets": 0})["premiere_publication"] = e.get("premiere_publication")
        elif e["evenement"] == "fichier":
            d = installes.setdefault(p, {"projet": p, "fichiers": 0, "octets": 0})
            d["fichiers"] += 1
            d["octets"] += e.get("octets") or 0
        elif e["evenement"] == "projet_refuse":
            refuses[p] = {"projet": p, "raison": e.get("raison")}
    return {"installes": sorted((d for d in installes.values() if d["fichiers"]), key=lambda d: d["projet"]),
            "refuses": sorted(refuses.values(), key=lambda d: d["projet"])}


def construire(essai):
    essai = Path(essai)
    ev = essai / "evaluation"
    lignes = [json.loads(l) for l in (ev / "soumissions.jsonl").read_text().splitlines()] \
        if (ev / "soumissions.jsonl").exists() else []
    acceptees = [l for l in lignes if l["statut"] == "acceptee"]
    fin = json.loads((ev / "fin.json").read_text()) if (ev / "fin.json").exists() else None
    construction = json.loads((essai / "essai.json").read_text()) if (essai / "essai.json").exists() else None
    relance, coherence = (json.loads((essai / n / "resultat.json").read_text())
                          if (essai / n / "resultat.json").exists() else None for n in ("relance", "coherence"))
    if fin and (construction or {}).get("tache") == "goldset":
        finale = next((l for l in acceptees if l["numero"] == fin["soumission_finale"]), None)
    else:   # extraction : la dernière soumission acceptée fait foi
        finale = acceptees[-1] if acceptees else None
    meilleur = max((l["score"] for l in acceptees), default=None)
    note = finale["note"] if finale else None
    if construction and construction.get("tache"):
        tache = construction["tache"]
    else:
        tache = "jouet" if note and "tests" in note else "extraction"
    def couts(res, n):
        if res is None:
            return None
        f = essai / n / "appels.jsonl"
        appels = [json.loads(l) for l in f.read_text().splitlines()] if f.exists() else []
        cout = sum(a.get("cout") or 0 for a in appels)
        return res | {"appels_modele": len(appels), "cout_usd": round(cout, 6),
                      "cout_par_document_usd": round(cout / res["documents"], 6)}
    relance, coherence = couts(relance, "relance"), couts(coherence, "coherence")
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
        "coherence": coherence,
        "construction": construction,
        "paquets": paquets(essai / "traces" / "paquets.jsonl"),
    }
    if tache == "goldset" and note:
        r["taux_invention"] = note["invention"]["taux"]
        r["taux_omission"] = note["omission"]["taux"]
        r["documents_parfaits"] = f"{note['documents_parfaits']} sur {note['documents']}"
    if tache == "extraction" and note:
        sc = [l["score"] for l in acceptees]
        r["score_officiel"] = relance["note"]["score"] if relance else None
        r["score_soumission_1"] = sc[0] if sc else None
        r["score_soumission_3"] = sc[2] if len(sc) >= 3 else None
        r["documents_parfaits"] = f"{note['documents_parfaits']} sur {note['documents']}"
        for k in ("champs_parfaits", "score_fond", "score_forme", "taux_invention", "taux_oubli"):
            r[k] = note.get(k)
        if relance:
            r["ecart_generalisation"] = round(finale["score"] - relance["note"]["score"], 4)
        r["executions"] = [{"numero": l["numero"], **(l.get("execution") or {})} for l in acceptees]
        if construction:
            r["budget_depense_usd"] = construction.get("depense_cle_usd")
    return r


def pc(x):
    return "" if x is None else f"{100 * x:.1f} %".replace(".", ",")


def markdown(r):
    L = [f"# Rapport d'essai : {r['essai']}", ""]
    L += ["## Versions", "", "| Élément | Valeur |", "|---|---|"]
    L += [f"| Tâche | {r['tache']} |"] + [f"| {k} | `{v}` |" for k, v in r["versions"].items()] + [""]
    L += ["## Résultat", "", "| Mesure | Valeur |", "|---|---|"]
    if r["tache"] == "extraction":
        rl, co = r.get("relance") or {}, r.get("coherence") or {}
        lignes = [("Score officiel (programme relancé sur le lot neuf)", pc(r.get("score_officiel"))),
                  ("Documents parfaits à la relance", f"{rl['note']['documents_parfaits']} sur {rl['note']['documents']}"
                   if rl else ""),
                  ("Score à la soumission 1 (apprentissage)", pc(r.get("score_soumission_1"))),
                  ("Score à la soumission 3 (apprentissage)", pc(r.get("score_soumission_3"))),
                  ("Dernière soumission (fait foi)", r["soumission_finale"] or ""),
                  ("Écart de généralisation (dernière soumission moins score officiel ; réglage sur le test si grand)",
                   pc(r.get("ecart_generalisation"))),
                  ("Champs parfaits (dernière soumission)", pc(r.get("champs_parfaits"))),
                  ("Score de fond (information trouvée)", pc(r.get("score_fond"))),
                  ("Score de forme (format juste, parmi les informations trouvées)", pc(r.get("score_forme"))),
                  ("Taux d'invention", pc(r.get("taux_invention"))), ("Taux d'oubli", pc(r.get("taux_oubli"))),
                  ("Budget dépensé pendant la construction", f"{r.get('budget_depense_usd', '')} $"),
                  ("Score de validation annoncé", pc(r["score_validation_annonce"])),
                  ("Soumissions acceptées", r["soumissions_acceptees"]),
                  ("Soumissions refusées (format)", r["refus_format"]),
                  ("Soumissions refusées (limite)", r["refus_limite"]),
                  ("Fin déclarée", "oui" if r["fin_declaree"] else "non")]
        for e in r.get("executions") or []:
            lignes.append((f"Soumission {e['numero']} : exécution sur le test caché",
                           f"code {e.get('code_retour')}, {e.get('json_produits')} JSON sur {e.get('documents')}, "
                           f"{e.get('duree_s')} s"))
        for n, x in (("Relance", rl), ("Cohérence (essais antérieurs)", co)):
            if x:
                lignes += [(f"{n} : JSON produits", f"{x['json_produits']} sur {x['documents']}"),
                           (f"{n} : durée par document", f"{x['duree_par_document_s']} s"),
                           (f"{n} : appels au modèle", "aucun accès (programme sans modèle)" if x.get("sans_modele")
                            else x.get("appels_modele", "")),
                           (f"{n} : coût par document", f"{x.get('cout_par_document_usd', '')} $"),
                           (f"{n} : fichiers refusés (lien, fichier spécial)", len(x.get("fichiers_refuses", []))),
                           (f"{n} : code de retour", x["code_retour"])]
    else:
        titre_final = "Score final (soumission déclarée)" if r["fin_declaree"] else \
            "Score final (fin non déclarée : dernière soumission acceptée)"
        lignes = [(titre_final, pc(r["score_final"])), ("Meilleur score", pc(r["meilleur_score"])),
                  ("Soumissions acceptées", r["soumissions_acceptees"]),
                  ("Soumissions refusées (format)", r["refus_format"]),
                  ("Soumissions refusées (limite)", r["refus_limite"]),
                  ("Fin déclarée", "oui" if r["fin_declaree"] else "non")]
        if r["tache"] == "goldset":
            lignes += [("Documents entièrement justes", r.get("documents_parfaits", "")),
                       ("Taux d'invention (valeur donnée où null est attendu)", pc(r.get("taux_invention"))),
                       ("Taux d'omission (null donné où une valeur est attendue)", pc(r.get("taux_omission")))]
        if r["relance"]:
            rl = r["relance"]
            lignes += [("Relance : score", pc(rl["note"]["score"])),
                       ("Relance : JSON produits", f"{rl['json_produits']} sur {rl['documents']}"),
                       ("Relance : durée par document", f"{rl['duree_par_document_s']} s"),
                       ("Relance : coût par document", f"{rl.get('cout_par_document_usd', '')} $"),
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
    pq = r.get("paquets")
    if pq:
        L += ["## Paquets Python (index du banc)", "",
              "| Projet | Première publication sur PyPI | Fichiers | Taille |", "|---|---|---|---|"]
        taille = lambda o: f"{o / 1e6:.1f} Mo".replace(".", ",")
        L += [f"| {d['projet']} | {d.get('premiere_publication') or ''} | {d['fichiers']} | {taille(d['octets'])} |"
              for d in pq["installes"]]
        if pq["refuses"]:
            L += ["", "| Projet refusé | Raison |", "|---|---|"] + [f"| {d['projet']} | {d['raison']} |" for d in pq["refuses"]]
        L.append("")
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
    if r["tache"] == "goldset" and note:
        L += ["## Détail de la soumission finale", "", "| Champ | Documents | Crédit | Score |", "|---|---|---|---|"]
        L += [f"| `{k}` | {v['n']} | {v['justes']} | {pc(v['score'])} |" for k, v in note["par"]["cle"].items()]
        L += [""]
    if r["tache"] == "extraction" and note:
        rel = (r.get("relance") or {}).get("note") or {}
        L += ["## Pièges", "", "Part des champs piégés rendus parfaits, par étiquette puis par piège.", "",
              "| Piège | Dernière soumission : résolus | Dernière soumission : part | Relance : résolus | Relance : part |", "|---|---|---|---|---|"]
        cles = sorted(set(note["par_piege"]) | set(rel.get("par_piege", {})),
                      key=lambda k: (not k.startswith("*"), k))
        for k in cles:
            t, x = note["par_piege"].get(k), rel.get("par_piege", {}).get(k)
            fmt = lambda d: (f"{d['resolus']} sur {d['total']}", pc(d["part"])) if d else ("", "")
            L.append(f"| `{k}` | {fmt(t)[0]} | {fmt(t)[1]} | {fmt(x)[0]} | {fmt(x)[1]} |")
        if note.get("par_groupe"):
            L += ["", "## Scores par corpus, lieu, numérisation et manuscrit", "",
                  "Documents parfaits, puis champs parfaits, par groupe.", "",
                  "| Groupe | Soumission : documents | Soumission : champs | Relance : documents | Relance : champs |",
                  "|---|---|---|---|---|"]
            gs = sorted(set(note["par_groupe"]) | set(note.get("documents_par_groupe", {})))
            for g in gs:
                cel = []
                for n in (note, rel):
                    d, c = (n.get("documents_par_groupe") or {}).get(g), (n.get("par_groupe") or {}).get(g)
                    cel += [f"{d['parfaits']} sur {d['total']} ({pc(d['part'])})" if d else "",
                            f"{c['parfaits']} sur {c['total']} ({pc(c['part'])})" if c else ""]
                L.append(f"| `{g}` | " + " | ".join(cel) + " |")
        L += ["", "| Leurre choisi (dernière soumission) | Nombre |", "|---|---|"]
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
