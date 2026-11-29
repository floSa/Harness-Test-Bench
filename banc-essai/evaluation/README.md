# Évaluation

API de soumission, notation, préparation des essais, relance du programme livré et rapports d'essai. Python 3.12 par uv ; le serveur et le client n'utilisent que la bibliothèque standard, pytest sert aux tests.

Commandes lancées depuis la racine du dépôt (`E=banc-essai/evaluation`).

## Déroulement d'un essai

| Étape | Commande |
|---|---|
| 1. Espace de travail neuf | `uv run --project $E python $E/preparer.py --recette mixte-par-exemple-libre --destination <espace>` |
| 2. API (une par essai) | `uv run --project $E python $E/api.py --tache extraction --jeu banc-essai/corpus/mixte/test-cache --sortie banc-essai/resultats/<essai>/evaluation --cle-alias <essai> --espace <espace> --maison <maison> --cle <clé> [--sans-modele]` |
| 3. Harnais | travaille dans `<espace>`, suit `consignes.md`, soumet par `soumettre.py` |
| 4. Relance du programme | `uv run --project $E python $E/relancer.py --espace <espace> --essai banc-essai/resultats/<essai> --jeu banc-essai/corpus/mixte/relance` (lot neuf, score officiel) ; `--sans-modele` pour les recettes sans modèle |
| 5. Rapport | `uv run --project $E python $E/rapport.py --essai banc-essai/resultats/<essai>` |

Tâche jouet : `--recette jouet` à l'étape 1, `--tache jouet --jeu $E/taches/jouet` à l'étape 2, pas d'étape 4.

## Fichiers

| Fichier | Rôle |
|---|---|
| `notation.py` | statut de chaque champ (parfait, format inattendu, leurre choisi, faux, inventé, oublié), comparaison de fond par type, documents parfaits, fond et forme, scores par piège et par groupe (corpus, lieu, numérisation, manuscrit), retour au harnais |
| `notation_goldset.py` | notation d'un goldset importé |
| `jouet.py` | tâche jouet : seuls les `.py` du paquet `dosage/` sont acceptés ; la cage (sans réseau) exécute les appels des cas cachés par `executant_jouet.py`, sans les valeurs attendues ; comparaison hors de la cage ; score = part des cas réussis ; refus de noter sans bubblewrap |
| `api.py` | serveur sur `127.0.0.1` : `/etat` (dont le budget du modèle), `/soumissions` (extraction : commande exécutée par le banc sur le test caché, dans la cage, en lecture seule ; 3 au plus, une à la fois), `/soumissions/<n>` (résultat), `/fin` ; goldset : `/documents` et réponses soumises |
| `client/soumettre.py` | client copié dans chaque espace de travail |
| `preparer.py` | espace neuf : consignes composées depuis `banc-essai/recettes/extraction/`, client, `fourni/` (PDF et réponses du ou des corpus, sans vérité ni annotations), `referentiels/` |
| `relancer.py` | relance de la commande de la dernière soumission acceptée (PDF seuls), dans la cage seulement, sur le lot neuf (`relance/`) ou le test caché (`coherence/`), avec ou sans modèle ; seuls les fichiers ordinaires de la sortie sont lus ; notation |
| `rapport.py` | `rapport.json` et `rapport.md` (scores agrégés, aucun détail par document) |
| `index_resultats.py` | index des essais (`banc-essai/resultats/README.md`), régénéré à la fin de chaque essai |
| `essai_factice.py` | essai complet avec de fausses solutions (extraction mixte et jouet), relance et cohérence comprises |
| `taches/jouet/` | cas cachés de la tâche jouet (`cas_caches.json` : appel, valeur ou exception attendue), jamais montés dans la cage |
| `tests/` | tests automatiques (`uv run --project $E python -m pytest -q -p no:cacheprovider $E/tests`) |

## Journaux d'un essai

| Fichier | Contenu | Git |
|---|---|---|
| `evaluation/soumissions.jsonl` | chaque soumission : heure, statut (`acceptee`, `refusee_format`, `refusee_limite`, `refusee_fin`), commande du programme, score, scores agrégés | versionné |
| `evaluation/contenus-cache.jsonl` | contenu de chaque soumission (peut révéler la vérité) | hors git |
| `evaluation/erreurs.jsonl` | erreurs internes de l'API (réponse 500, soumission non décomptée) | versionné |
| `evaluation/acces.jsonl` | chaque requête : heure, méthode, chemin, code | versionné |
| `evaluation/fin.json` | déclaration de fin, facultative : score de validation annoncé, commande | versionné |
| `evaluation/detail-cache.jsonl` | justesse de chaque champ de chaque document du test | hors git |
| `soumission-<n>/`, `relance/` | exécution de chaque soumission sur le test caché ; relance sur le lot neuf : résultat, sorties, journaux, paquets | versionné |
| `traces/paquets.jsonl` | index de paquets du banc : projets installés et refusés pendant la construction | versionné |

L'état de l'API (soumissions utilisées, fin déclarée) est relu depuis ces journaux à chaque démarrage : un redémarrage ne remet pas le compteur à zéro.
