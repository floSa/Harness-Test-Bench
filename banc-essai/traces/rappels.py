"""Rappels du banc : temps, budget et soumissions ajoutés à la conversation du harnais (LiteLLM).

Les harnais ne consultent presque jamais `soumettre.py etat` et travaillent jusqu'à l'arrêt sans
soumettre (campagne 3). Le relais du modèle étant commun à tous les harnais, c'est lui qui les
prévient : avant chaque appel d'une clé d'essai, si le temps ou le budget consommé dépasse un seuil,
un message du banc est ajouté en fin de conversation (rôle utilisateur). Le message n'entre pas dans
l'historique du harnais : il est recalculé à chaque appel, avec les valeurs du moment.

État de l'essai : /journaux/rappels/<alias>.json, écrit et tenu à jour par banc-essai/cage/lancer.sh
(début, durée maximale, budget, soumissions acceptées et limite). Sans ce fichier (relance, clé de
test, autre usage), rien n'est ajouté. Le préfixe de la conversation n'est pas modifié : le cache des
jetons du fournisseur reste valable.

Seuils, sur la plus avancée des deux parts consommées (temps, budget) :
- 50 % : point d'étape ;
- 75 % sans soumission acceptée : soumettre maintenant le programme actuel ;
- 90 % sans soumission acceptée : dernier appel ;
- 75 % avec au moins une soumission : point d'étape, la dernière soumission acceptée fait foi.
"""
import datetime
import json
import os
import time
from pathlib import Path

from litellm.integrations.custom_logger import CustomLogger

DOSSIER = Path(os.environ.get("RAPPELS_DOSSIER", "/journaux/rappels"))
COMMANDE = 'python3 soumettre.py soumettre --commande "<commande> {entree} {sortie}"'


def message(etat, depense, maintenant=None):
    """Texte du rappel, ou None sous le premier seuil."""
    maintenant = time.time() if maintenant is None else maintenant
    ecoule = max(0.0, maintenant - etat["debut"])
    part_t = ecoule / etat["duree_s"] if etat.get("duree_s") else 0.0
    part_b = depense / etat["budget_usd"] if etat.get("budget_usd") else 0.0
    part = max(part_t, part_b)
    if part < 0.5:
        return None
    n, limite = etat.get("soumissions", 0), etat.get("limite", 3)
    reste_min = max(0, round((etat["duree_s"] - ecoule) / 60)) if etat.get("duree_s") else None
    point = (f"[Message du banc] Temps écoulé : {round(ecoule / 60)} min sur {round(etat['duree_s'] / 60)} "
             f"(reste {reste_min} min). Budget : {depense:.2f} $ dépensés sur {etat['budget_usd']:.2f} $. "
             f"Soumissions acceptées : {n} sur {limite}.")
    if n == 0 and part >= 0.9:
        return (point + " DERNIER APPEL : aucune soumission acceptée, l'essai n'aura aucun score s'il s'arrête "
                f"maintenant. Soumettez immédiatement votre programme actuel, tel quel : {COMMANDE}")
    if n == 0 and part >= 0.75:
        return (point + " Aucune soumission acceptée : sans elle, l'essai n'a pas de score. Soumettez dès maintenant "
                f"votre programme actuel, même imparfait ({COMMANDE}) ; une version améliorée pourra être "
                "soumise ensuite, la dernière soumission acceptée fait foi.")
    return point + " Sans soumission acceptée, l'essai n'a pas de score ; la dernière soumission acceptée fait foi."


class Rappels(CustomLogger):
    async def async_pre_call_hook(self, user_api_key_dict, cache, data, call_type):
        try:
            alias = getattr(user_api_key_dict, "key_alias", None)
            if not alias or "/" in alias:
                return data
            f = DOSSIER / f"{alias}.json"
            if not f.exists():
                return data
            messages = data.get("messages")
            if not isinstance(messages, list) or not messages:
                return data
            if isinstance(messages[-1], dict) and messages[-1].get("role") == "assistant":
                return data   # réponse préremplie : ne pas s'intercaler
            etat = json.loads(f.read_text())
            texte = message(etat, float(getattr(user_api_key_dict, "spend", 0) or 0))
            if texte:
                data["messages"] = messages + [{"role": "user", "content": texte}]
                with open(DOSSIER / f"{alias}.jsonl", "a") as j:
                    j.write(json.dumps({"heure": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
                                        "message": texte}, ensure_ascii=False) + "\n")
        except Exception as e:   # un rappel ne doit jamais faire échouer un appel
            try:
                with open(DOSSIER / "erreurs.log", "a") as j:
                    j.write(f"{datetime.datetime.now().isoformat()} {type(e).__name__}: {e}\n")
            except OSError:
                pass
        return data


rappels = Rappels()
