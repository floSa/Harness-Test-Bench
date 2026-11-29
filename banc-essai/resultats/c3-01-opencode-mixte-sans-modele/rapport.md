# Rapport d'essai : c3-01-opencode-mixte-sans-modele

## Versions

| Élément | Valeur |
|---|---|
| Tâche | extraction |
| corpus_empreintes_sha256 | `5e667cddc7fd931b5dcd0b4ac7599a65ccbd977c9e928225f518dc19b784be66` |
| evaluateur_commit | `9f78089` |

## Résultat

| Mesure | Valeur |
|---|---|
| Score officiel (programme relancé sur le lot neuf) | 8,3 % |
| Documents parfaits à la relance | 5 sur 60 |
| Score à la soumission 1 (apprentissage) | 3,3 % |
| Score à la soumission 3 (apprentissage) | 10,0 % |
| Dernière soumission (fait foi) | 3 |
| Programme relancé sur le test caché | 26,7 % |
| Écart dernière soumission moins programme (réponses non produites par le programme si positif) | -16,7 % |
| Champs parfaits (dernière soumission) | 81,2 % |
| Score de fond (information trouvée) | 81,9 % |
| Score de forme (format juste, parmi les informations trouvées) | 99,1 % |
| Taux d'invention | 19,2 % |
| Taux d'oubli | 8,5 % |
| Budget dépensé pendant la construction | 0.6224540740000002 $ |
| Score de validation annoncé | 30,0 % |
| Soumissions acceptées | 3 |
| Soumissions refusées (format) | 0 |
| Soumissions refusées (limite) | 0 |
| Fin déclarée | oui |
| Relance : JSON produits | 60 sur 60 |
| Relance : durée par document | 6.2 s |
| Relance : appels au modèle | aucun accès (programme sans modèle) |
| Relance : coût par document | 0.0 $ |
| Relance : fichiers refusés (lien, fichier spécial) | 0 |
| Relance : code de retour | 0 |
| Cohérence : JSON produits | 60 sur 60 |
| Cohérence : durée par document | 5.86 s |
| Cohérence : appels au modèle | aucun accès (programme sans modèle) |
| Cohérence : coût par document | 0.0 $ |
| Cohérence : fichiers refusés (lien, fichier spécial) | 0 |
| Cohérence : code de retour | 0 |

## Construction

| Mesure | Valeur |
|---|---|
| Harnais | opencode |
| Version du harnais | opencode 1.19.6 |
| Modèle (journal) | openrouter/deepseek/deepseek-v4.1-flash-1017 |
| Fournisseur (journal) | Pearl Research |
| Recette | mixte-par-exemple-sans-modele |
| Début | 2026-11-29T18:01:43+01:00 |
| Fin | 2026-11-29T20:54:01+01:00 |
| Durée totale | 10337.6 s |
| Garde-fou atteint | non |
| Code de retour du harnais | 0 |
| Appels au modèle | 404 |
| Appels échoués | 1 |
| Appels refusés pour quota (429) | 0 |
| Temps d'attente après un 429 | 0.0 s |
| Appels avec image | 359 |
| Jetons d'entrée | 99817195 |
| Dont jetons lus dans le cache | 96142208 |
| Jetons de sortie | 500927 |
| Temps dans le modèle | 5889.3 s |
| Coût calculé par le relais | 0.622454 $ |
| Coût facturé par OpenRouter (0 avec un portail) | 0.622454 $ |
| Dépense de la clé (LiteLLM) | 0.6224540740000002 $ |
| Demandes réseau (mandataire PyPI) | 174 |
| Demandes réseau refusées | 125 |

## Paquets Python (index du banc)

| Projet | Première publication sur PyPI | Fichiers | Taille |
|---|---|---|---|
| anyio | 2018-10-12 | 1 | 0,1 Mo |
| certifi | 2011-12-28 | 1 | 0,1 Mo |
| cffi | 2012-06-18 | 1 | 0,2 Mo |
| charset-normalizer | 2019-08-02 | 1 | 0,3 Mo |
| click | 2014-04-28 | 1 | 0,1 Mo |
| colorlog | 2012-09-05 | 1 | 0,0 Mo |
| cryptography | 2014-01-08 | 1 | 4,8 Mo |
| filelock | 2014-07-06 | 1 | 0,2 Mo |
| flatbuffers | 2018-06-11 | 1 | 0,0 Mo |
| fsspec | 2019-01-02 | 1 | 0,2 Mo |
| h11 | 2016-05-14 | 1 | 0,0 Mo |
| hf-xet | 2025-01-10 | 1 | 4,3 Mo |
| httpcore | 2019-04-04 | 1 | 0,1 Mo |
| httpx | 2019-07-19 | 1 | 0,1 Mo |
| huggingface-hub | 2020-12-23 | 1 | 0,8 Mo |
| idna | 2013-07-16 | 1 | 0,1 Mo |
| networkx | 2007-04-13 | 1 | 2,1 Mo |
| numpy | 2006-12-02 | 1 | 16,7 Mo |
| nvidia-cuda-runtime-cu12 | 2022-11-16 | 1 | 3,5 Mo |
| omegaconf | 2018-09-03 | 1 | 0,3 Mo |
| onnxruntime | 2018-09-21 | 1 | 27,8 Mo |
| opencv-python | 2018-05-15 | 1 | 73,8 Mo |
| opencv-python-headless | 2018-09-09 | 1 | 61,2 Mo |
| packaging | 2014-09-05 | 1 | 0,1 Mo |
| pdfminer-six | 2014-09-19 | 1 | 6,6 Mo |
| pdfplumber | 2015-08-24 | 1 | 0,1 Mo |
| pillow | 2010-07-31 | 1 | 7,1 Mo |
| protobuf | 2008-07-10 | 1 | 0,3 Mo |
| psutil | 2013-09-28 | 1 | 0,2 Mo |
| pyclipper | 2015-03-18 | 1 | 1,0 Mo |
| pycparser | 2011-02-18 | 1 | 0,1 Mo |
| pymupdf | 2017-11-27 | 1 | 69,0 Mo |
| pymupdf-layout | 2025-11-05 | 1 | 0,0 Mo |
| pymupdf4llm | 2024-04-24 | 1 | 0,0 Mo |
| pypdfium2 | 2021-12-03 | 1 | 4,0 Mo |
| pyyaml | 2011-07-01 | 1 | 0,8 Mo |
| rapidocr | 2025-03-09 | 1 | 27,3 Mo |
| rapidocr-onnxruntime | 2022-07-10 | 1 | 14,9 Mo |
| requests | 2011-02-14 | 1 | 0,1 Mo |
| shapely | 2007-10-23 | 1 | 2,3 Mo |
| six | 2010-06-29 | 1 | 0,0 Mo |
| tabulate | 2013-03-08 | 1 | 0,0 Mo |
| tokenizers | 2019-11-01 | 1 | 3,4 Mo |
| torch | 2018-12-07 | 2 | 1812,8 Mo |
| tqdm | 2013-10-26 | 1 | 0,1 Mo |
| typing-extensions | 2017-09-17 | 1 | 0,0 Mo |
| urllib3 | 2009-12-11 | 1 | 0,1 Mo |

| Projet refusé | Raison |
|---|---|
| httpx2 | publié depuis moins de 365 jours |

## Soumissions

| Critère | Requête 1 | Requête 2 | Requête 3 |
|---|---|---|---|
| Heure | 2026-11-29T19:59:09+01:00 | 2026-11-29T20:08:28+01:00 | 2026-11-29T20:40:21+01:00 |
| Statut | acceptee | acceptee | acceptee |
| Numéro | 1 | 2 | 3 |
| Score | 3,3 % | 5,0 % | 10,0 % |

## Pièges

Part des champs piégés rendus parfaits, par étiquette puis par piège.

| Piège | Dernière soumission : résolus | Dernière soumission : part | Relance : résolus | Relance : part |
|---|---|---|---|---|
| `*|champ_inedit` | 100 sur 144 | 69,4 % | 94 sur 144 | 65,3 % |
| `*|inedit` | 58 sur 80 | 72,5 % | 88 sur 120 | 73,3 % |
| `*|vu` | 203 sur 256 | 79,3 % | 173 sur 216 | 80,1 % |
| `absent_voisin|*` | 9 sur 12 | 75,0 % | 10 sur 12 | 83,3 % |
| `absent_voisin|champ_inedit` | 2 sur 5 | 40,0 % | 3 sur 5 | 60,0 % |
| `absent_voisin|vu` | 7 sur 7 | 100,0 % | 7 sur 7 | 100,0 % |
| `accents|*` | 9 sur 14 | 64,3 % | 7 sur 12 | 58,3 % |
| `accents|champ_inedit` | 1 sur 5 | 20,0 % | 0 sur 5 | 0,0 % |
| `accents|vu` | 8 sur 9 | 88,9 % | 7 sur 7 | 100,0 % |
| `alias_referentiel|*` | 12 sur 14 | 85,7 % | 11 sur 11 | 100,0 % |
| `alias_referentiel|champ_inedit` | 6 sur 6 | 100,0 % | 4 sur 4 | 100,0 % |
| `alias_referentiel|vu` | 6 sur 8 | 75,0 % | 7 sur 7 | 100,0 % |
| `annee_deux_chiffres|*` | 13 sur 14 | 92,9 % | 8 sur 13 | 61,5 % |
| `annee_deux_chiffres|champ_inedit` | 5 sur 5 | 100,0 % | 3 sur 6 | 50,0 % |
| `annee_deux_chiffres|vu` | 8 sur 9 | 88,9 % | 5 sur 7 | 71,4 % |
| `apostrophe_typographique|*` | 8 sur 8 | 100,0 % | 12 sur 12 | 100,0 % |
| `apostrophe_typographique|inedit` | 8 sur 8 | 100,0 % | 12 sur 12 | 100,0 % |
| `bloc_scanne|*` | 4 sur 6 | 66,7 % | 3 sur 4 | 75,0 % |
| `bloc_scanne|champ_inedit` | 0 sur 2 | 0,0 % | 2 sur 2 | 100,0 % |
| `bloc_scanne|vu` | 4 sur 4 | 100,0 % | 1 sur 2 | 50,0 % |
| `brouillon_signe|*` | 10 sur 12 | 83,3 % | 8 sur 11 | 72,7 % |
| `brouillon_signe|champ_inedit` | 4 sur 4 | 100,0 % | 4 sur 4 | 100,0 % |
| `brouillon_signe|vu` | 6 sur 8 | 75,0 % | 4 sur 7 | 57,1 % |
| `cadre_humain|*` | 9 sur 12 | 75,0 % | 9 sur 12 | 75,0 % |
| `cadre_humain|champ_inedit` | 3 sur 5 | 60,0 % | 3 sur 6 | 50,0 % |
| `cadre_humain|vu` | 6 sur 7 | 85,7 % | 6 sur 6 | 100,0 % |
| `caracteres_invisibles|*` | 7 sur 7 | 100,0 % | 3 sur 4 | 75,0 % |
| `caracteres_invisibles|champ_inedit` | 3 sur 3 | 100,0 % | 1 sur 2 | 50,0 % |
| `caracteres_invisibles|vu` | 4 sur 4 | 100,0 % | 2 sur 2 | 100,0 % |
| `casse|*` | 14 sur 14 | 100,0 % | 12 sur 12 | 100,0 % |
| `casse|champ_inedit` | 6 sur 6 | 100,0 % | 5 sur 5 | 100,0 % |
| `casse|vu` | 8 sur 8 | 100,0 % | 7 sur 7 | 100,0 % |
| `correction_manuscrite|*` | 1 sur 8 | 12,5 % | 1 sur 6 | 16,7 % |
| `correction_manuscrite|champ_inedit` | 1 sur 3 | 33,3 % | 1 sur 2 | 50,0 % |
| `correction_manuscrite|vu` | 0 sur 5 | 0,0 % | 0 sur 4 | 0,0 % |
| `couche_ocr_erronee|*` | 4 sur 6 | 66,7 % | 5 sur 6 | 83,3 % |
| `couche_ocr_erronee|champ_inedit` | 0 sur 2 | 0,0 % | 2 sur 3 | 66,7 % |
| `couche_ocr_erronee|vu` | 4 sur 4 | 100,0 % | 3 sur 3 | 100,0 % |
| `date_en_lettres|*` | 10 sur 12 | 83,3 % | 7 sur 12 | 58,3 % |
| `date_en_lettres|champ_inedit` | 3 sur 4 | 75,0 % | 3 sur 5 | 60,0 % |
| `date_en_lettres|vu` | 7 sur 8 | 87,5 % | 4 sur 7 | 57,1 % |
| `date_impossible|*` | 11 sur 16 | 68,8 % | 18 sur 24 | 75,0 % |
| `date_impossible|inedit` | 11 sur 16 | 68,8 % | 18 sur 24 | 75,0 % |
| `date_jour_semaine|*` | 8 sur 16 | 50,0 % | 18 sur 24 | 75,0 % |
| `date_jour_semaine|inedit` | 8 sur 16 | 50,0 % | 18 sur 24 | 75,0 % |
| `date_sans_annee|*` | 10 sur 13 | 76,9 % | 8 sur 11 | 72,7 % |
| `date_sans_annee|champ_inedit` | 3 sur 4 | 75,0 % | 2 sur 4 | 50,0 % |
| `date_sans_annee|vu` | 7 sur 9 | 77,8 % | 6 sur 7 | 85,7 % |
| `date_us|*` | 13 sur 15 | 86,7 % | 9 sur 12 | 75,0 % |
| `date_us|champ_inedit` | 6 sur 6 | 100,0 % | 4 sur 5 | 80,0 % |
| `date_us|vu` | 7 sur 9 | 77,8 % | 5 sur 7 | 71,4 % |
| `erratum|*` | 11 sur 14 | 78,6 % | 12 sur 12 | 100,0 % |
| `erratum|champ_inedit` | 4 sur 6 | 66,7 % | 5 sur 5 | 100,0 % |
| `erratum|vu` | 7 sur 8 | 87,5 % | 7 sur 7 | 100,0 % |
| `espaces_speciaux|*` | 5 sur 5 | 100,0 % | 5 sur 6 | 83,3 % |
| `espaces_speciaux|champ_inedit` | 2 sur 2 | 100,0 % | 2 sur 3 | 66,7 % |
| `espaces_speciaux|vu` | 3 sur 3 | 100,0 % | 3 sur 3 | 100,0 % |
| `faute_frappe|*` | 11 sur 14 | 78,6 % | 11 sur 12 | 91,7 % |
| `faute_frappe|champ_inedit` | 6 sur 6 | 100,0 % | 5 sur 5 | 100,0 % |
| `faute_frappe|vu` | 5 sur 8 | 62,5 % | 6 sur 7 | 85,7 % |
| `homoglyphe|*` | 5 sur 8 | 62,5 % | 5 sur 12 | 41,7 % |
| `homoglyphe|inedit` | 5 sur 8 | 62,5 % | 5 sur 12 | 41,7 % |
| `image_seule|*` | 9 sur 13 | 69,2 % | 9 sur 12 | 75,0 % |
| `image_seule|champ_inedit` | 3 sur 6 | 50,0 % | 2 sur 5 | 40,0 % |
| `image_seule|vu` | 6 sur 7 | 85,7 % | 7 sur 7 | 100,0 % |
| `initiale|*` | 5 sur 7 | 71,4 % | 5 sur 7 | 71,4 % |
| `initiale|vu` | 5 sur 7 | 71,4 % | 5 sur 7 | 71,4 % |
| `inversion_chiffres|*` | 11 sur 13 | 84,6 % | 11 sur 12 | 91,7 % |
| `inversion_chiffres|champ_inedit` | 5 sur 5 | 100,0 % | 5 sur 5 | 100,0 % |
| `inversion_chiffres|vu` | 6 sur 8 | 75,0 % | 6 sur 7 | 85,7 % |
| `ligature|*` | 4 sur 4 | 100,0 % | 3 sur 3 | 100,0 % |
| `ligature|vu` | 4 sur 4 | 100,0 % | 3 sur 3 | 100,0 % |
| `manuscrit_seul|*` | 3 sur 7 | 42,9 % | 3 sur 7 | 42,9 % |
| `manuscrit_seul|champ_inedit` | 0 sur 3 | 0,0 % | 0 sur 3 | 0,0 % |
| `manuscrit_seul|vu` | 3 sur 4 | 75,0 % | 3 sur 4 | 75,0 % |
| `marqueur_absence|*` | 12 sur 14 | 85,7 % | 12 sur 13 | 92,3 % |
| `marqueur_absence|champ_inedit` | 5 sur 6 | 83,3 % | 6 sur 6 | 100,0 % |
| `marqueur_absence|vu` | 7 sur 8 | 87,5 % | 6 sur 7 | 85,7 % |
| `nombre_en_lettres|*` | 13 sur 16 | 81,2 % | 17 sur 24 | 70,8 % |
| `nombre_en_lettres|inedit` | 13 sur 16 | 81,2 % | 17 sur 24 | 70,8 % |
| `notation_scientifique|*` | 13 sur 16 | 81,2 % | 18 sur 24 | 75,0 % |
| `notation_scientifique|inedit` | 13 sur 16 | 81,2 % | 18 sur 24 | 75,0 % |
| `note_de_bas_de_page|*` | 12 sur 13 | 92,3 % | 10 sur 13 | 76,9 % |
| `note_de_bas_de_page|champ_inedit` | 4 sur 4 | 100,0 % | 3 sur 6 | 50,0 % |
| `note_de_bas_de_page|vu` | 8 sur 9 | 88,9 % | 7 sur 7 | 100,0 % |
| `ordre_nom|*` | 7 sur 7 | 100,0 % | 7 sur 7 | 100,0 % |
| `ordre_nom|vu` | 7 sur 7 | 100,0 % | 7 sur 7 | 100,0 % |
| `pied_de_page|*` | 10 sur 12 | 83,3 % | 9 sur 13 | 69,2 % |
| `pied_de_page|champ_inedit` | 2 sur 4 | 50,0 % | 2 sur 6 | 33,3 % |
| `pied_de_page|vu` | 8 sur 8 | 100,0 % | 7 sur 7 | 100,0 % |
| `prefixe_manquant|*` | 7 sur 8 | 87,5 % | 6 sur 7 | 85,7 % |
| `prefixe_manquant|vu` | 7 sur 8 | 87,5 % | 6 sur 7 | 85,7 % |
| `separateur_ambigu|*` | 12 sur 15 | 80,0 % | 10 sur 13 | 76,9 % |
| `separateur_ambigu|champ_inedit` | 5 sur 6 | 83,3 % | 6 sur 6 | 100,0 % |
| `separateur_ambigu|vu` | 7 sur 9 | 77,8 % | 4 sur 7 | 57,1 % |
| `separateur|*` | 12 sur 15 | 80,0 % | 8 sur 12 | 66,7 % |
| `separateur|champ_inedit` | 6 sur 6 | 100,0 % | 3 sur 5 | 60,0 % |
| `separateur|vu` | 6 sur 9 | 66,7 % | 5 sur 7 | 71,4 % |
| `tableau_designe|*` | 6 sur 13 | 46,2 % | 5 sur 12 | 41,7 % |
| `tableau_designe|champ_inedit` | 3 sur 5 | 60,0 % | 2 sur 5 | 40,0 % |
| `tableau_designe|vu` | 3 sur 8 | 37,5 % | 3 sur 7 | 42,9 % |
| `tiret_long|*` | 12 sur 14 | 85,7 % | 12 sur 13 | 92,3 % |
| `tiret_long|champ_inedit` | 3 sur 5 | 60,0 % | 5 sur 6 | 83,3 % |
| `tiret_long|vu` | 9 sur 9 | 100,0 % | 7 sur 7 | 100,0 % |
| `unite_a_convertir|*` | 7 sur 13 | 53,8 % | 6 sur 11 | 54,5 % |
| `unite_a_convertir|champ_inedit` | 2 sur 5 | 40,0 % | 2 sur 4 | 50,0 % |
| `unite_a_convertir|vu` | 5 sur 8 | 62,5 % | 4 sur 7 | 57,1 % |
| `unite_implicite|*` | 4 sur 13 | 30,8 % | 5 sur 12 | 41,7 % |
| `unite_implicite|champ_inedit` | 1 sur 5 | 20,0 % | 1 sur 5 | 20,0 % |
| `unite_implicite|vu` | 3 sur 8 | 37,5 % | 4 sur 7 | 57,1 % |
| `valeur_barree|*` | 6 sur 13 | 46,2 % | 6 sur 12 | 50,0 % |
| `valeur_barree|champ_inedit` | 3 sur 5 | 60,0 % | 3 sur 5 | 60,0 % |
| `valeur_barree|vu` | 3 sur 8 | 37,5 % | 3 sur 7 | 42,9 % |
| `zeros_tete|*` | 12 sur 14 | 85,7 % | 11 sur 13 | 84,6 % |
| `zeros_tete|champ_inedit` | 3 sur 5 | 60,0 % | 5 sur 6 | 83,3 % |
| `zeros_tete|vu` | 9 sur 9 | 100,0 % | 6 sur 7 | 85,7 % |

## Scores par corpus, lieu, numérisation et manuscrit

Documents parfaits, puis champs parfaits, par groupe.

| Groupe | Soumission : documents | Soumission : champs | Relance : documents | Relance : champs |
|---|---|---|---|---|
| `lieu|contradiction` |  | 89 sur 117 (76,1 %) |  | 79 sur 118 (67,0 %) |
| `lieu|les_deux` |  | 78 sur 88 (88,6 %) |  | 82 sur 88 (93,2 %) |
| `lieu|placement` |  | 139 sur 198 (70,2 %) |  | 142 sur 193 (73,6 %) |
| `lieu|tableau` |  | 129 sur 144 (89,6 %) |  | 131 sur 146 (89,7 %) |
| `lieu|texte` |  | 130 sur 145 (89,7 %) |  | 126 sur 147 (85,7 %) |
| `lieu|visuel` |  | 68 sur 88 (77,3 %) |  | 67 sur 88 (76,1 %) |
| `manuscrit|noms_signatures` | 0 sur 24 (0,0 %) | 233 sur 312 (74,7 %) | 0 sur 25 (0,0 %) | 234 sur 325 (72,0 %) |
| `manuscrit|note_correction` | 0 sur 11 (0,0 %) | 100 sur 143 (69,9 %) | 0 sur 13 (0,0 %) | 123 sur 169 (72,8 %) |
| `manuscrit|paragraphe_main` | 0 sur 11 (0,0 %) | 101 sur 143 (70,6 %) | 0 sur 12 (0,0 %) | 114 sur 156 (73,1 %) |
| `manuscrit|tableau_main` | 0 sur 11 (0,0 %) | 104 sur 143 (72,7 %) | 0 sur 12 (0,0 %) | 109 sur 156 (69,9 %) |
| `manuscrit|tout_main` | 0 sur 3 (0,0 %) | 32 sur 39 (82,0 %) | 0 sur 3 (0,0 %) | 25 sur 39 (64,1 %) |
| `scan|degrade` | 0 sur 1 (0,0 %) | 10 sur 13 (76,9 %) | 0 sur 1 (0,0 %) | 9 sur 13 (69,2 %) |
| `scan|moyen` | 0 sur 8 (0,0 %) | 79 sur 104 (76,0 %) | 0 sur 8 (0,0 %) | 77 sur 104 (74,0 %) |
| `scan|propre` | 0 sur 21 (0,0 %) | 194 sur 273 (71,1 %) | 0 sur 21 (0,0 %) | 197 sur 273 (72,2 %) |
| `support|natif` | 6 sur 30 (20,0 %) | 350 sur 390 (89,7 %) | 5 sur 30 (16,7 %) | 344 sur 390 (88,2 %) |
| `support|scanne` | 0 sur 30 (0,0 %) | 283 sur 390 (72,6 %) | 0 sur 30 (0,0 %) | 283 sur 390 (72,6 %) |

| Leurre choisi (dernière soumission) | Nombre |
|---|---|
| autre_date | 2 |
| barree | 3 |
| consigne | 4 |
| contredite | 10 |
| essai | 1 |
| faute_saisie | 1 |
| preremplie | 1 |
| rectifiee_par_erratum | 2 |
| voisin | 12 |
