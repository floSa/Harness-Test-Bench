# Corpus du banc

Rapports d'intervention fictifs (PDF) et leur vérité terrain. Cahier des charges : [documentations/cahier-des-charges-corpus.md](../../documentations/cahier-des-charges-corpus.md).

## Commandes

Depuis `banc-essai/corpus/` :

| Commande | Effet |
|---|---|
| `uv run python plan.py` | tire le plan des 60 documents et écrit `plan-equilibre.md` |
| `uv run python generer.py` | génère les 60 documents dans `fourni/`, `test-cache/`, `relance/` |
| `uv run python generer.py --exemples` | un document par style dans `exemples/` (plan à graine séparée) |
| `uv run python generer.py --sortie DIR` | régénère ailleurs, pour comparer les empreintes |
| `uv run python dossiers.py` | tâche 2 : 26 dossiers d'équipement dans `dossiers/fourni/`, `dossiers/test-cache/`, `dossiers/relance/` |
| `uv run python controler.py` | contrôle les PDF générés contre la vérité et le plan |
| `sha256sum -c empreintes.sha256` | vérifie que les fichiers générés n'ont pas changé |

## Contenu d'un dossier de jeu

| Fichier | Contenu |
|---|---|
| `doc-NNN.pdf` | le rapport |
| `reponses/doc-NNN.json` | les 15 valeurs attendues |
| `verite/doc-NNN.json` | valeurs, emplacements, pièges, écritures et leurres avec leur cadre |
| `annotations/doc-NNN.pdf` | le rapport annoté (vert : valeur juste ; rouge numéroté : leurre ; orange : valeur barrée) |
| `verite.csv` | une ligne par document et par champ |

`test-cache/`, `relance/` et leurs équivalents sous `dossiers/` ne sont jamais versionnés ni copiés dans un espace de travail de harnais.

## Modules

| Module | Rôle |
|---|---|
| `univers.py` | noms inventés (marques, familles, prestataires, personnes, sites) |
| `plan.py` | composition, emplacements et pièges de chaque document, équilibrage |
| `donnees.py` | tirage des valeurs et des leurres d'un document |
| `formats.py` | nombres, unités, dates |
| `textes.py` | phrases de remplissage, titres, statut en phrase |
| `base.py`, `base_flux.py`, `flux.py`, `mise_en_page.py`, `dessins.py` | briques de rendu communes |
| `style_*.py` | les 5 mises en page |
| `verite.py` | vérité terrain et PDF annoté |

## Tâche 2 : dossiers d'équipement

| Fichier | Contenu |
|---|---|
| `dossiers/<jeu>/dos-NNN/piece-NN.pdf` | pièces du dossier, dans le désordre |
| `dossiers/<jeu>/reponses/dos-NNN.json` | réponse attendue : équipement, interventions retenues, statut actuel |
| `dossiers/<jeu>/verite/dos-NNN.json` | nature de chaque pièce (rapport retenu, version remplacée, équipement jumeau, rapport annulé, avis d'annulation, rectificatif) |
| `dossiers/<jeu>/verite/dos-NNN/piece-NN.json` | vérité détaillée de chaque rapport (format de la tâche 1) |

## Suite d'extraction gouvernée (version 3)

Cahier des charges : [documentations/cahier-des-charges-extraction-v3.md](../../documentations/cahier-des-charges-extraction-v3.md). 100 rapports (40 fournis, 30 au test caché, 30 à la relance), 13 champs au format canonique de la gouvernance des données, 41 pièges étiquetés `vu`, `champ_inedit` ou `inedit`.

| Commande (depuis `banc-essai/corpus/`) | Effet |
|---|---|
| `uv run python gv_plan.py` | tire le plan et écrit `gouvernee/plan-equilibre.md` (agrégats) |
| `uv run python gv_generer.py` | génère `gouvernee/fourni/`, `gouvernee/test-cache/`, `gouvernee/relance/` et les référentiels |
| `uv run python gv_controler.py` | contrôles de qualité, dont la solution de référence à 100 % |
| `uv run python gv_resoudre.py` | solution de référence seule |
| `cd gouvernee && sha256sum -c empreintes.sha256` | vérifie que les fichiers générés n'ont pas changé |

| Module | Rôle |
|---|---|
| `gv_canon.py` | champs, formats canoniques, unités, chiffre de contrôle, nombres et dates en toutes lettres |
| `gv_univers.py` | référentiels des sites et des constructeurs, prestataires, personnes |
| `gv_plan.py` | catalogue des pièges (champs vus et inédits) et plan des 100 documents |
| `gv_document.py` | tirage des valeurs et écritures piégées |
| `gv_contenu.py` | occurrences (valeurs, leurres de même sens, voisins, indices) et zones d'un document |
| `gv_rendu.py` | rendu PDF, quatre gabarits, polices DejaVu |
| `gv_generer.py` | vérité, réponses, annotations, référentiels, schéma |
| `gv_resoudre.py` | solution de référence, qui ne lit jamais la valeur attendue |
| `gv_controler.py` | contrôles de qualité |

| Fichier d'un jeu | Contenu |
|---|---|
| `gv-NNN.pdf` | le rapport |
| `reponses/gv-NNN.json` | les 13 valeurs canoniques |
| `verite/gv-NNN.json` | par champ : valeur, équivalents, écritures, pièges et étiquettes, indices, leurres ; toutes les occurrences |
| `annotations/gv-NNN.pdf` | rapport annoté (vert : valeur juste ; rouge : leurre ; bleu : marqueur d'absence) et page de synthèse |
| `schema.json`, `verite.csv` | types et formats des champs ; une ligne par document et par champ |

`gouvernee/referentiels/` (sites, constructeurs) est donné au harnais avec le jeu fourni. `gouvernee/test-cache/` et `gouvernee/relance/` ne sont jamais versionnés.

## Suite d'extraction gouvernée (version 4)

Projet : `documentations/projet-suite-gouvernee-v4.md`. Deux corpus de 100 documents : natif (PDF né numérique, couche texte exacte, aucun manuscrit) et scanné (pages en image, sans couche texte, écriture à la main localisée). Reprend le plan des pièges, les écritures et la vérité de la version 3 ; ajoute le lieu de la bonne valeur (tableau, texte, les deux, contradiction, visuel), la grille d'entrée, les tableaux à entrées multiples, le schéma, les cases à cocher et le texte rédigé.

| Commande (depuis `banc-essai/corpus/`) | Effet |
|---|---|
| `uv run python gv4_plan.py` | bilan du plan des deux corpus (lieux, pièges par document, manuscrit) |
| `uv run python gv4_generer.py --exemples` | trois documents d'exemple dans `gouvernee-v4/exemples/` |
| `uv run python gv4_generer.py --ids nat-004 scn-011` | quelques documents (mise au point) |
| `uv run python gv4_generer.py` | les 200 documents dans `gouvernee-v4/<natif\|scanne>/<fourni\|test-cache\|relance>/` (environ 4 min) |
| `uv run python gv4_lecture.py --cache DIR` | relit les 100 scannés par OCR (Docker) et écrit `gouvernee-v4/controle-lecture.md` |
| `cd gouvernee-v4 && sha256sum -c empreintes.sha256` | vérifie que les fichiers versionnés n'ont pas changé |

| Fichier | Rôle |
|---|---|
| `gv4_plan.py` | deux corpus, pièges par support, lieux, éléments manuscrits |
| `gv4_contenu.py` | occurrences : lieux, contradictions, essais, schéma, cases, manuscrit |
| `gv4_textes.py` | phrases du texte rédigé (français, anglais) |
| `gv4_rendu.py` | grille, tableaux croisés, schéma, cases, texte, signatures |
| `gv_main.py` | écriture à la main (polices de `polices/manuscrites/`) et passage au scanner (Augraphy) |
| `gv4_generer.py` | rendu, numérisation, vérité, annotations, contrôles |
| `gv4_lecture.py` | contrôle de lisibilité du corpus scanné par OCR |

