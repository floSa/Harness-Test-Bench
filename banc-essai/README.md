# Banc d'essai

Tout ce qu'il faut pour faire passer un harnais d'agent sur une tâche d'extraction, isolé, mesuré et noté, puis comparer les harnais entre eux. Les harnais eux-mêmes sont dans [`harnais/`](../harnais/README.md).

## Comment se déroule un essai

```mermaid
flowchart LR
    subgraph poste["Poste"]
        L["lancer.sh"] --> E["Espace neuf<br/>consignes, jeu fourni"]
        L --> K["Clé de l'essai<br/>(plafonnée)"]
        L --> A["API de soumission<br/>127.0.0.1:8765"]
        subgraph cage["Cage bubblewrap"]
            H["Harnais"]
        end
        E --> H
        H -->|"5 soumissions"| A
        H -->|"clé de l'essai"| R["Relais LiteLLM<br/>127.0.0.1:4100"]
        L --> RL["Relance du workflow<br/>sur des documents neufs"]
        L --> RP["Rapport d'essai"]
    end
    R --> F["Fournisseur du modèle<br/>OpenRouter ou portail"]
```

1. Le lanceur prépare un espace neuf (consignes, documents fournis avec leurs réponses), crée une clé du modèle propre à l'essai et démarre l'API de soumission.
2. Le harnais, dans la cage, construit un workflow d'extraction, le soumet au plus 5 fois sur un test caché, puis déclare sa fin avec la commande de son workflow.
3. Le lanceur supprime la clé, relance ce workflow sans le harnais sur des documents dont il n'a jamais vu les réponses (jeu de relance ; pour la tâche goldset, les documents du test), collecte les traces et écrit le rapport.

Tâche goldset :

| Jeu du goldset | Rôle dans un essai |
|---|---|
| `train` | jeu fourni au harnais, avec les réponses |
| `val` | jeu fourni au harnais, avec les réponses (pour valider son workflow) |
| `test` | test caché, noté par l'API ; puis relance du workflow livré : note de référence |

## Contenu

| Dossier ou fichier | Rôle | Documentation |
|---|---|---|
| `modele.env` | modèle servi aux harnais : fournisseur, nom, contexte, vision, prix, plafond | [modele-et-fournisseur.md](documentation/modele-et-fournisseur.md) |
| `traces/` | relais LiteLLM vers le fournisseur, clés d'essai, journal de chaque appel, vérificateur du portail | [traces/README.md](traces/README.md) |
| `cage/` | lanceur d'essai, cage bubblewrap, filtre réseau, collecte, sonde de preuve | [cage/README.md](cage/README.md), [lancer-un-essai.md](documentation/lancer-un-essai.md) |
| `evaluation/` | API de soumission, notation des trois tâches, préparation de l'espace, relance, rapports, tests | [evaluation/README.md](evaluation/README.md) |
| `corpus/` | corpus public (rapports et dossiers fictifs), import et démonstration d'un goldset | [corpus/README.md](corpus/README.md), [goldset.md](documentation/goldset.md) |
| `recettes/` | consignes données aux harnais, par recette | |
| `resultats/` | un dossier par essai sur le corpus public (versionné) | [resultats/README.md](resultats/README.md) |
| `resultats-goldset/` | un dossier par essai sur un goldset de l'entreprise (jamais versionné) | |
| `captures/` | outils de captures d'écran pour la documentation | [captures/README.md](captures/README.md) |
| `documentation/` | pages détaillées : modèle, goldset, essais, sécurité | [documentation/README.md](documentation/README.md) |

## Tâches et recettes

| Recette | Tâche | Ce qui est mesuré |
|---|---|---|
| `jouet` | petit paquet Python noté par des tests cachés | que le harnais tourne dans la cage, de bout en bout (quelques centimes) |
| `sans-aide`, `avec-aide` | 15 valeurs dans des rapports d'intervention fictifs ; « avec aide » ajoute une ontologie | extraction de base |
| `dossiers` | recoupement des pièces d'un dossier d'équipement (rapports annulés, remplacés, rectificatifs) | raisonnement sur plusieurs documents |
| `goldset` | les champs d'un goldset importé (PDF de l'entreprise et leurs réponses) | la tâche réelle de l'entreprise |
| `gouvernee-format-ecrit`, `gouvernee-par-exemple` | 13 valeurs au format canonique d'une base gouvernée, 41 pièges ; format écrit dans les consignes ou seulement visible dans les exemples ; 3 soumissions, retour par champ | trouver, mettre en forme, déduire la valeur qui fait foi, généraliser ([cahier des charges](../documentations/cahier-des-charges-extraction-v3.md)) |
| `gv4-<natif\|scanne\|mixte>-<format-ecrit\|par-exemple>` (6 recettes) | suite gouvernée v4 : corpus natif (texte sélectionnable), scanné (pages en image, manuscrit localisé) ou les deux ; valeur dans un tableau, le texte, les deux, en contradiction ou sur un visuel ; 3 soumissions, retour par champ ; rapport par corpus, lieu, numérisation et manuscrit | idem, plus lire un document non structuré (OCR, vision) ([projet v4](../documentations/projet-suite-gouvernee-v4.md)) |

## Commandes essentielles

Depuis la racine du dépôt :

```bash
banc-essai/traces/demarrer.sh                         # démarrer le relais du modèle
python3 banc-essai/traces/verifier_portail.py         # vérifier le fournisseur du modèle
banc-essai/cage/lancer.sh sonde jouet                 # prouver la cage (44 vérifications)
banc-essai/cage/lancer.sh <harnais> jouet             # premier essai d'un harnais
python3 banc-essai/corpus/importer_goldset.py         # importer un goldset
python3 banc-essai/corpus/consignes_goldset.py        # consignes du goldset (schéma validé)
uv run --project banc-essai/evaluation python banc-essai/evaluation/verifier_api.py   # API de test (10 vérifications)
harnais/verifier-connexion.sh <harnais>               # branchement d'un harnais au modèle (un message)
banc-essai/cage/lancer.sh <harnais> goldset           # essai sur le goldset
banc-essai/cage/lancer.sh <harnais> gouvernee-par-exemple   # essai sur la suite d'extraction gouvernée
banc-essai/cage/lancer.sh <harnais> gv4-mixte-par-exemple   # essai sur la suite gouvernée v4, corpus natif et scanné
python3 banc-essai/cage/suivi.py <essai>              # suivre un essai
uv run --project banc-essai/evaluation pytest banc-essai/evaluation/tests   # tests automatiques du banc
```

## Règles du banc

| Règle | Raison |
|---|---|
| un seul essai à la fois sur la machine | mesures non perturbées, une seule API de soumission |
| aucun harnais ne voit la vraie clé du fournisseur | une clé plafonnée par essai, supprimée à la fin |
| le test caché et la relance ne sont jamais visibles du harnais | sinon la note ne mesure plus rien |
| les données d'un goldset de l'entreprise ne sont jamais versionnées | dépôt public ; garde-fous dans [securite-et-donnees.md](documentation/securite-et-donnees.md) |
