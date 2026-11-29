# Corpus du banc

Corpus d'extraction gouvernée : rapports d'intervention fictifs (machines de remplissage et de dosage, en français et en anglais), 13 valeurs à rendre au format canonique d'une base de données, 41 sortes de pièges. Deux corpus de 100 documents chacun :

| Critère | `natif/` | `scanne/` |
|---|---|---|
| PDF | né numérique, couche texte exacte | pages en image, sans couche texte |
| Écriture à la main | aucune | localisée : noms des signataires, tableau rempli à la main, note de correction, paragraphe d'observations ; 10 documents remplis presque entièrement à la main |
| Numérisation | sans objet | propre 70 %, moyenne 26 %, dégradée 4 % |
| Jeux | `fourni/` (40, versionné), `test-cache/` (30), `relance/` (30) | idem |

`mixte/` réunit les jeux cachés des deux corpus par des liens (recettes `mixte-*`). Spécification complète : [cahier des charges du corpus](../../documentations/cahier-des-charges-corpus.md).

## Commandes

Depuis `banc-essai/corpus/` :

| Commande | Effet |
|---|---|
| `uv run python plan.py` | bilan du plan des deux corpus (lieux de la bonne valeur, pièges par document, manuscrit, numérisation) |
| `uv run python generer.py` | les 200 documents, les référentiels et `mixte/` (environ 4 min) |
| `uv run python generer.py --exemples` | trois documents d'exemple dans `exemples/` |
| `uv run python generer.py --ids nat-004 scn-011 --sortie DIR` | quelques documents, ailleurs (mise au point) |
| `uv run python generer.py --mixte` | `mixte/` seulement |
| `uv run python resoudre.py` | solution de référence sur les jeux des deux corpus (100 % attendu) |
| `uv run python controle_lecture.py --cache DIR` | relit les 100 documents scannés par OCR (Docker, image `jbarlow83/ocrmypdf`) et écrit `controle-lecture.md` |
| `sha256sum -c empreintes.sha256` | vérifie que les fichiers versionnés n'ont pas changé |

## Contenu d'un dossier de jeu

| Fichier | Contenu | Donné au harnais |
|---|---|---|
| `<id>.pdf` | le rapport | oui (fourni ; test par l'API) |
| `reponses/<id>.json` | les 13 valeurs canoniques | oui pour le jeu fourni |
| `verite/<id>.json` | valeurs, équivalents, écritures, pièges et étiquettes, indices, leurres, occurrences, lieu de chaque valeur, support, manuscrit, numérisation | jamais |
| `annotations/<id>.pdf` | le rapport avec les cadres des valeurs (vert), leurres (rouge), marqueurs (bleu), et une page de synthèse | jamais ; non versionné pour le scanné (régénérable) |
| `schema.json`, `verite.csv` | schéma des champs ; vérité à plat | jamais |

`referentiels/` (sites, constructeurs) est donné au harnais avec le jeu fourni. `test-cache/`, `relance/` et `mixte/` ne sont jamais versionnés.

## Modules

| Module | Rôle |
|---|---|
| `canon.py` | champs, format canonique, unités, synonymes du statut, écritures des nombres et des dates |
| `univers.py` | référentiels (sites, constructeurs), prestataires, personnes, noms inventés |
| `pieges.py` | catalogue des 41 pièges, compatibilités, pose sur le document le moins chargé |
| `plan.py` | deux corpus : pièges par support, lieu de la bonne valeur, éléments manuscrits, qualité de numérisation |
| `document.py` | valeurs du document et leurs écritures piégées |
| `contenu.py` | occurrences et zones : placements, contradictions, essais, schéma, cases à cocher, manuscrit |
| `textes.py` | phrases du texte rédigé (français, anglais) |
| `rendu.py` | rendu PDF : grille d'entrée, tableaux à entrées multiples, schéma, cases, texte, signatures |
| `manuscrit.py` | écriture à la main (polices de `polices/manuscrites/`, licences jointes) et passage au scanner (Augraphy) |
| `dessins.py` | logos, signatures, trame des images |
| `generer.py` | génération, numérisation, vérité, annotations, contrôles |
| `resoudre.py` | solution de référence (ne lit jamais la valeur attendue) |
| `controle_lecture.py` | contrôle de lisibilité du corpus scanné par OCR |
| `importer_goldset.py`, `consignes_goldset.py`, `goldset_demo.py` | import d'un goldset de l'entreprise et ses consignes ([goldset.md](../documentation/goldset.md)) |

Les anciens corpus (extraction de 35 rapports, dossiers d'équipement, première suite gouvernée) et leurs générateurs sont dans `banc-essai/archives/`, hors git ; ils restent dans l'historique du dépôt.
