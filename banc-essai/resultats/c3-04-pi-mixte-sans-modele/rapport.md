# Rapport d'essai : c3-04-pi-mixte-sans-modele

## Versions

| Élément | Valeur |
|---|---|
| Tâche | extraction |
| corpus_empreintes_sha256 | `5e667cddc7fd931b5dcd0b4ac7599a65ccbd977c9e928225f518dc19b784be66` |
| evaluateur_commit | `33e959c` |

## Résultat

| Mesure | Valeur |
|---|---|
| Score officiel (programme relancé sur le lot neuf) | 0,0 % |
| Documents parfaits à la relance | 0 sur 60 |
| Score à la soumission 1 (apprentissage) | 0,0 % |
| Score à la soumission 3 (apprentissage) | 0,0 % |
| Dernière soumission (fait foi) | 3 |
| Écart de généralisation (dernière soumission moins score officiel ; réglage sur le test si grand) | 0,0 % |
| Champs parfaits (dernière soumission) | 69,0 % |
| Score de fond (information trouvée) | 70,9 % |
| Score de forme (format juste, parmi les informations trouvées) | 97,3 % |
| Taux d'invention | 42,3 % |
| Taux d'oubli | 10,2 % |
| Budget dépensé pendant la construction | 0.4600231580000001 $ |
| Score de validation annoncé | 18,8 % |
| Soumissions acceptées | 3 |
| Soumissions refusées (format) | 0 |
| Soumissions refusées (limite) | 0 |
| Fin déclarée | oui |
| Soumission 1 : exécution sur le test caché | code 0, 60 JSON sur 60, 235.2 s |
| Soumission 2 : exécution sur le test caché | code 0, 60 JSON sur 60, 251.4 s |
| Soumission 3 : exécution sur le test caché | code 0, 60 JSON sur 60, 251.6 s |
| Relance : JSON produits | 60 sur 60 |
| Relance : durée par document | 4.08 s |
| Relance : appels au modèle | aucun accès (programme sans modèle) |
| Relance : coût par document | 0.0 $ |
| Relance : fichiers refusés (lien, fichier spécial) | 0 |
| Relance : code de retour | 0 |

## Construction

| Mesure | Valeur |
|---|---|
| Harnais | pi |
| Version du harnais | pi 1.5.2 |
| Modèle (journal) | openrouter/deepseek/deepseek-v4.1-flash-1017 |
| Fournisseur (journal) |  |
| Recette | mixte-par-exemple-sans-modele |
| Début | 2026-11-30T03:42:30+01:00 |
| Fin | 2026-11-30T06:23:27+01:00 |
| Durée totale | 9656.6 s |
| Garde-fou atteint | non |
| Code de retour du harnais | 0 |
| Appels au modèle | 364 |
| Appels échoués | 0 |
| Appels refusés pour quota (429) | 0 |
| Temps d'attente après un 429 | 0.0 s |
| Appels avec image | 352 |
| Jetons d'entrée | 103971621 |
| Dont jetons lus dans le cache | 102331136 |
| Jetons de sortie | 236685 |
| Temps dans le modèle | 3483.0 s |
| Coût calculé par le relais | 0.460023 $ |
| Coût facturé par OpenRouter (0 avec un portail) | 0.460023 $ |
| Dépense de la clé (LiteLLM) | 0.4600231580000001 $ |
| Demandes réseau (mandataire PyPI) | 505 |
| Demandes réseau refusées | 476 |

## Paquets Python (index du banc)

| Projet | Première publication sur PyPI | Fichiers | Taille |
|---|---|---|---|
| cuda-bindings | 2025-01-25 | 1 | 8,4 Mo |
| cuda-pathfinder | 2025-07-16 | 1 | 0,1 Mo |
| cuda-toolkit | 2025-06-29 | 1 | 0,0 Mo |
| filelock | 2014-07-06 | 1 | 0,2 Mo |
| flatbuffers | 2018-06-11 | 1 | 0,0 Mo |
| fsspec | 2019-01-02 | 1 | 0,2 Mo |
| jinja2 | 2008-06-09 | 1 | 0,1 Mo |
| markupsafe | 2010-06-22 | 1 | 0,0 Mo |
| mpmath | 2007-09-28 | 1 | 0,5 Mo |
| networkx | 2007-04-13 | 1 | 2,1 Mo |
| numpy | 2006-12-02 | 1 | 15,7 Mo |
| nvidia-cublas | 2020-09-18 | 1 | 404,9 Mo |
| nvidia-cuda-cccl | 2025-04-04 | 1 | 4,1 Mo |
| nvidia-cuda-cupti | 2020-09-18 | 1 | 12,0 Mo |
| nvidia-cuda-nvrtc | 2020-09-18 | 1 | 47,0 Mo |
| nvidia-cuda-runtime | 2020-09-18 | 1 | 2,3 Mo |
| nvidia-cudnn-cu13 | 2025-04-09 | 1 | 519,2 Mo |
| nvidia-cufft | 2020-09-18 | 1 | 218,3 Mo |
| nvidia-cufile | 2025-04-04 | 1 | 1,4 Mo |
| nvidia-cusolver | 2020-09-18 | 1 | 227,9 Mo |
| nvidia-cusparse | 2020-09-18 | 1 | 151,0 Mo |
| nvidia-cusparselt-cu13 | 2025-04-09 | 1 | 170,1 Mo |
| nvidia-nccl-cu13 | 2025-04-09 | 1 | 216,0 Mo |
| nvidia-nvjitlink | 2025-04-04 | 1 | 46,6 Mo |
| nvidia-nvshmem-cu13 | 2025-04-09 | 1 | 135,4 Mo |
| nvidia-nvtx | 2020-09-18 | 1 | 0,2 Mo |
| onnxruntime | 2018-09-21 | 1 | 27,8 Mo |
| opencv-python | 2018-05-15 | 1 | 73,8 Mo |
| packaging | 2014-09-05 | 1 | 0,1 Mo |
| pillow | 2010-07-31 | 1 | 7,1 Mo |
| protobuf | 2008-07-10 | 1 | 0,3 Mo |
| psutil | 2013-09-28 | 1 | 0,2 Mo |
| pyclipper | 2015-03-18 | 1 | 1,0 Mo |
| pymupdf | 2017-11-27 | 1 | 69,0 Mo |
| pymupdf-layout | 2025-11-05 | 1 | 0,0 Mo |
| pymupdf4llm | 2024-04-24 | 1 | 0,0 Mo |
| pyyaml | 2011-07-01 | 1 | 0,8 Mo |
| rapidocr-onnxruntime | 2022-07-10 | 1 | 14,9 Mo |
| safetensors | 2022-09-22 | 1 | 0,5 Mo |
| setuptools | 2006-05-12 | 1 | 0,9 Mo |
| shapely | 2007-10-23 | 1 | 2,3 Mo |
| six | 2010-06-29 | 1 | 0,0 Mo |
| sympy | 2008-04-26 | 1 | 6,3 Mo |
| tabulate | 2013-03-08 | 1 | 0,0 Mo |
| torch | 2018-12-07 | 1 | 539,2 Mo |
| tqdm | 2013-10-26 | 1 | 0,1 Mo |
| triton | 2021-05-26 | 1 | 285,7 Mo |
| typing-extensions | 2017-09-17 | 1 | 0,0 Mo |

## Soumissions

| Critère | Requête 1 | Requête 2 | Requête 3 | Requête 4 | Requête 5 | Requête 6 |
|---|---|---|---|---|---|---|
| Heure | 2026-11-30T05:54:12+01:00 | 2026-11-30T05:54:12+01:00 | 2026-11-30T06:07:08+01:00 | 2026-11-30T06:07:08+01:00 | 2026-11-30T06:18:39+01:00 | 2026-11-30T06:18:39+01:00 |
| Statut | lancee | acceptee | lancee | acceptee | lancee | acceptee |
| Numéro | 1 | 1 | 2 | 2 | 3 | 3 |
| Score |  | 0,0 % |  | 0,0 % |  | 0,0 % |

## Pièges

Part des champs piégés rendus parfaits, par étiquette puis par piège.

| Piège | Dernière soumission : résolus | Dernière soumission : part | Relance : résolus | Relance : part |
|---|---|---|---|---|
| `*|champ_inedit` | 80 sur 144 | 55,6 % | 75 sur 144 | 52,1 % |
| `*|inedit` | 10 sur 80 | 12,5 % | 18 sur 120 | 15,0 % |
| `*|vu` | 190 sur 256 | 74,2 % | 161 sur 216 | 74,5 % |
| `absent_voisin|*` | 8 sur 12 | 66,7 % | 9 sur 12 | 75,0 % |
| `absent_voisin|champ_inedit` | 2 sur 5 | 40,0 % | 3 sur 5 | 60,0 % |
| `absent_voisin|vu` | 6 sur 7 | 85,7 % | 6 sur 7 | 85,7 % |
| `accents|*` | 10 sur 14 | 71,4 % | 7 sur 12 | 58,3 % |
| `accents|champ_inedit` | 1 sur 5 | 20,0 % | 0 sur 5 | 0,0 % |
| `accents|vu` | 9 sur 9 | 100,0 % | 7 sur 7 | 100,0 % |
| `alias_referentiel|*` | 12 sur 14 | 85,7 % | 11 sur 11 | 100,0 % |
| `alias_referentiel|champ_inedit` | 6 sur 6 | 100,0 % | 4 sur 4 | 100,0 % |
| `alias_referentiel|vu` | 6 sur 8 | 75,0 % | 7 sur 7 | 100,0 % |
| `annee_deux_chiffres|*` | 12 sur 14 | 85,7 % | 12 sur 13 | 92,3 % |
| `annee_deux_chiffres|champ_inedit` | 4 sur 5 | 80,0 % | 5 sur 6 | 83,3 % |
| `annee_deux_chiffres|vu` | 8 sur 9 | 88,9 % | 7 sur 7 | 100,0 % |
| `apostrophe_typographique|*` | 0 sur 8 | 0,0 % | 1 sur 12 | 8,3 % |
| `apostrophe_typographique|inedit` | 0 sur 8 | 0,0 % | 1 sur 12 | 8,3 % |
| `bloc_scanne|*` | 4 sur 6 | 66,7 % | 4 sur 4 | 100,0 % |
| `bloc_scanne|champ_inedit` | 2 sur 2 | 100,0 % | 2 sur 2 | 100,0 % |
| `bloc_scanne|vu` | 2 sur 4 | 50,0 % | 2 sur 2 | 100,0 % |
| `brouillon_signe|*` | 7 sur 12 | 58,3 % | 6 sur 11 | 54,5 % |
| `brouillon_signe|champ_inedit` | 2 sur 4 | 50,0 % | 2 sur 4 | 50,0 % |
| `brouillon_signe|vu` | 5 sur 8 | 62,5 % | 4 sur 7 | 57,1 % |
| `cadre_humain|*` | 2 sur 12 | 16,7 % | 1 sur 12 | 8,3 % |
| `cadre_humain|champ_inedit` | 0 sur 5 | 0,0 % | 0 sur 6 | 0,0 % |
| `cadre_humain|vu` | 2 sur 7 | 28,6 % | 1 sur 6 | 16,7 % |
| `caracteres_invisibles|*` | 7 sur 7 | 100,0 % | 4 sur 4 | 100,0 % |
| `caracteres_invisibles|champ_inedit` | 3 sur 3 | 100,0 % | 2 sur 2 | 100,0 % |
| `caracteres_invisibles|vu` | 4 sur 4 | 100,0 % | 2 sur 2 | 100,0 % |
| `casse|*` | 14 sur 14 | 100,0 % | 11 sur 12 | 91,7 % |
| `casse|champ_inedit` | 6 sur 6 | 100,0 % | 4 sur 5 | 80,0 % |
| `casse|vu` | 8 sur 8 | 100,0 % | 7 sur 7 | 100,0 % |
| `correction_manuscrite|*` | 2 sur 8 | 25,0 % | 2 sur 6 | 33,3 % |
| `correction_manuscrite|champ_inedit` | 1 sur 3 | 33,3 % | 1 sur 2 | 50,0 % |
| `correction_manuscrite|vu` | 1 sur 5 | 20,0 % | 1 sur 4 | 25,0 % |
| `couche_ocr_erronee|*` | 3 sur 6 | 50,0 % | 2 sur 6 | 33,3 % |
| `couche_ocr_erronee|champ_inedit` | 1 sur 2 | 50,0 % | 0 sur 3 | 0,0 % |
| `couche_ocr_erronee|vu` | 2 sur 4 | 50,0 % | 2 sur 3 | 66,7 % |
| `date_en_lettres|*` | 6 sur 12 | 50,0 % | 5 sur 12 | 41,7 % |
| `date_en_lettres|champ_inedit` | 2 sur 4 | 50,0 % | 3 sur 5 | 60,0 % |
| `date_en_lettres|vu` | 4 sur 8 | 50,0 % | 2 sur 7 | 28,6 % |
| `date_impossible|*` | 1 sur 16 | 6,2 % | 1 sur 24 | 4,2 % |
| `date_impossible|inedit` | 1 sur 16 | 6,2 % | 1 sur 24 | 4,2 % |
| `date_jour_semaine|*` | 5 sur 16 | 31,2 % | 11 sur 24 | 45,8 % |
| `date_jour_semaine|inedit` | 5 sur 16 | 31,2 % | 11 sur 24 | 45,8 % |
| `date_sans_annee|*` | 6 sur 13 | 46,2 % | 10 sur 11 | 90,9 % |
| `date_sans_annee|champ_inedit` | 2 sur 4 | 50,0 % | 3 sur 4 | 75,0 % |
| `date_sans_annee|vu` | 4 sur 9 | 44,4 % | 7 sur 7 | 100,0 % |
| `date_us|*` | 14 sur 15 | 93,3 % | 10 sur 12 | 83,3 % |
| `date_us|champ_inedit` | 5 sur 6 | 83,3 % | 3 sur 5 | 60,0 % |
| `date_us|vu` | 9 sur 9 | 100,0 % | 7 sur 7 | 100,0 % |
| `erratum|*` | 12 sur 14 | 85,7 % | 9 sur 12 | 75,0 % |
| `erratum|champ_inedit` | 4 sur 6 | 66,7 % | 3 sur 5 | 60,0 % |
| `erratum|vu` | 8 sur 8 | 100,0 % | 6 sur 7 | 85,7 % |
| `espaces_speciaux|*` | 4 sur 5 | 80,0 % | 4 sur 6 | 66,7 % |
| `espaces_speciaux|champ_inedit` | 1 sur 2 | 50,0 % | 2 sur 3 | 66,7 % |
| `espaces_speciaux|vu` | 3 sur 3 | 100,0 % | 2 sur 3 | 66,7 % |
| `faute_frappe|*` | 9 sur 14 | 64,3 % | 9 sur 12 | 75,0 % |
| `faute_frappe|champ_inedit` | 5 sur 6 | 83,3 % | 5 sur 5 | 100,0 % |
| `faute_frappe|vu` | 4 sur 8 | 50,0 % | 4 sur 7 | 57,1 % |
| `homoglyphe|*` | 4 sur 8 | 50,0 % | 5 sur 12 | 41,7 % |
| `homoglyphe|inedit` | 4 sur 8 | 50,0 % | 5 sur 12 | 41,7 % |
| `image_seule|*` | 11 sur 13 | 84,6 % | 12 sur 12 | 100,0 % |
| `image_seule|champ_inedit` | 5 sur 6 | 83,3 % | 5 sur 5 | 100,0 % |
| `image_seule|vu` | 6 sur 7 | 85,7 % | 7 sur 7 | 100,0 % |
| `initiale|*` | 7 sur 7 | 100,0 % | 6 sur 7 | 85,7 % |
| `initiale|vu` | 7 sur 7 | 100,0 % | 6 sur 7 | 85,7 % |
| `inversion_chiffres|*` | 12 sur 13 | 92,3 % | 10 sur 12 | 83,3 % |
| `inversion_chiffres|champ_inedit` | 5 sur 5 | 100,0 % | 5 sur 5 | 100,0 % |
| `inversion_chiffres|vu` | 7 sur 8 | 87,5 % | 5 sur 7 | 71,4 % |
| `ligature|*` | 4 sur 4 | 100,0 % | 3 sur 3 | 100,0 % |
| `ligature|vu` | 4 sur 4 | 100,0 % | 3 sur 3 | 100,0 % |
| `manuscrit_seul|*` | 2 sur 7 | 28,6 % | 3 sur 7 | 42,9 % |
| `manuscrit_seul|champ_inedit` | 1 sur 3 | 33,3 % | 1 sur 3 | 33,3 % |
| `manuscrit_seul|vu` | 1 sur 4 | 25,0 % | 2 sur 4 | 50,0 % |
| `marqueur_absence|*` | 7 sur 14 | 50,0 % | 6 sur 13 | 46,2 % |
| `marqueur_absence|champ_inedit` | 2 sur 6 | 33,3 % | 1 sur 6 | 16,7 % |
| `marqueur_absence|vu` | 5 sur 8 | 62,5 % | 5 sur 7 | 71,4 % |
| `nombre_en_lettres|*` | 0 sur 16 | 0,0 % | 0 sur 24 | 0,0 % |
| `nombre_en_lettres|inedit` | 0 sur 16 | 0,0 % | 0 sur 24 | 0,0 % |
| `notation_scientifique|*` | 0 sur 16 | 0,0 % | 0 sur 24 | 0,0 % |
| `notation_scientifique|inedit` | 0 sur 16 | 0,0 % | 0 sur 24 | 0,0 % |
| `note_de_bas_de_page|*` | 7 sur 13 | 53,8 % | 7 sur 13 | 53,8 % |
| `note_de_bas_de_page|champ_inedit` | 0 sur 4 | 0,0 % | 0 sur 6 | 0,0 % |
| `note_de_bas_de_page|vu` | 7 sur 9 | 77,8 % | 7 sur 7 | 100,0 % |
| `ordre_nom|*` | 7 sur 7 | 100,0 % | 6 sur 7 | 85,7 % |
| `ordre_nom|vu` | 7 sur 7 | 100,0 % | 6 sur 7 | 85,7 % |
| `pied_de_page|*` | 10 sur 12 | 83,3 % | 10 sur 13 | 76,9 % |
| `pied_de_page|champ_inedit` | 2 sur 4 | 50,0 % | 3 sur 6 | 50,0 % |
| `pied_de_page|vu` | 8 sur 8 | 100,0 % | 7 sur 7 | 100,0 % |
| `prefixe_manquant|*` | 7 sur 8 | 87,5 % | 7 sur 7 | 100,0 % |
| `prefixe_manquant|vu` | 7 sur 8 | 87,5 % | 7 sur 7 | 100,0 % |
| `separateur_ambigu|*` | 4 sur 15 | 26,7 % | 6 sur 13 | 46,2 % |
| `separateur_ambigu|champ_inedit` | 1 sur 6 | 16,7 % | 2 sur 6 | 33,3 % |
| `separateur_ambigu|vu` | 3 sur 9 | 33,3 % | 4 sur 7 | 57,1 % |
| `separateur|*` | 13 sur 15 | 86,7 % | 8 sur 12 | 66,7 % |
| `separateur|champ_inedit` | 4 sur 6 | 66,7 % | 5 sur 5 | 100,0 % |
| `separateur|vu` | 9 sur 9 | 100,0 % | 3 sur 7 | 42,9 % |
| `tableau_designe|*` | 6 sur 13 | 46,2 % | 5 sur 12 | 41,7 % |
| `tableau_designe|champ_inedit` | 1 sur 5 | 20,0 % | 1 sur 5 | 20,0 % |
| `tableau_designe|vu` | 5 sur 8 | 62,5 % | 4 sur 7 | 57,1 % |
| `tiret_long|*` | 13 sur 14 | 92,9 % | 13 sur 13 | 100,0 % |
| `tiret_long|champ_inedit` | 4 sur 5 | 80,0 % | 6 sur 6 | 100,0 % |
| `tiret_long|vu` | 9 sur 9 | 100,0 % | 7 sur 7 | 100,0 % |
| `unite_a_convertir|*` | 8 sur 13 | 61,5 % | 3 sur 11 | 27,3 % |
| `unite_a_convertir|champ_inedit` | 3 sur 5 | 60,0 % | 1 sur 4 | 25,0 % |
| `unite_a_convertir|vu` | 5 sur 8 | 62,5 % | 2 sur 7 | 28,6 % |
| `unite_implicite|*` | 7 sur 13 | 53,8 % | 5 sur 12 | 41,7 % |
| `unite_implicite|champ_inedit` | 0 sur 5 | 0,0 % | 0 sur 5 | 0,0 % |
| `unite_implicite|vu` | 7 sur 8 | 87,5 % | 5 sur 7 | 71,4 % |
| `valeur_barree|*` | 0 sur 13 | 0,0 % | 0 sur 12 | 0,0 % |
| `valeur_barree|champ_inedit` | 0 sur 5 | 0,0 % | 0 sur 5 | 0,0 % |
| `valeur_barree|vu` | 0 sur 8 | 0,0 % | 0 sur 7 | 0,0 % |
| `zeros_tete|*` | 13 sur 14 | 92,9 % | 10 sur 13 | 76,9 % |
| `zeros_tete|champ_inedit` | 5 sur 5 | 100,0 % | 3 sur 6 | 50,0 % |
| `zeros_tete|vu` | 8 sur 9 | 88,9 % | 7 sur 7 | 100,0 % |

## Scores par corpus, lieu, numérisation et manuscrit

Documents parfaits, puis champs parfaits, par groupe.

| Groupe | Soumission : documents | Soumission : champs | Relance : documents | Relance : champs |
|---|---|---|---|---|
| `lieu|contradiction` |  | 76 sur 117 (65,0 %) |  | 67 sur 118 (56,8 %) |
| `lieu|les_deux` |  | 65 sur 88 (73,9 %) |  | 66 sur 88 (75,0 %) |
| `lieu|placement` |  | 103 sur 198 (52,0 %) |  | 96 sur 193 (49,7 %) |
| `lieu|tableau` |  | 122 sur 144 (84,7 %) |  | 121 sur 146 (82,9 %) |
| `lieu|texte` |  | 104 sur 145 (71,7 %) |  | 100 sur 147 (68,0 %) |
| `lieu|visuel` |  | 68 sur 88 (77,3 %) |  | 66 sur 88 (75,0 %) |
| `manuscrit|noms_signatures` | 0 sur 24 (0,0 %) | 213 sur 312 (68,3 %) | 0 sur 25 (0,0 %) | 205 sur 325 (63,1 %) |
| `manuscrit|note_correction` | 0 sur 11 (0,0 %) | 93 sur 143 (65,0 %) | 0 sur 13 (0,0 %) | 104 sur 169 (61,5 %) |
| `manuscrit|paragraphe_main` | 0 sur 11 (0,0 %) | 99 sur 143 (69,2 %) | 0 sur 12 (0,0 %) | 98 sur 156 (62,8 %) |
| `manuscrit|tableau_main` | 0 sur 11 (0,0 %) | 92 sur 143 (64,3 %) | 0 sur 12 (0,0 %) | 95 sur 156 (60,9 %) |
| `manuscrit|tout_main` | 0 sur 3 (0,0 %) | 30 sur 39 (76,9 %) | 0 sur 3 (0,0 %) | 25 sur 39 (64,1 %) |
| `scan|degrade` | 0 sur 1 (0,0 %) | 9 sur 13 (69,2 %) | 0 sur 1 (0,0 %) | 7 sur 13 (53,8 %) |
| `scan|moyen` | 0 sur 8 (0,0 %) | 62 sur 104 (59,6 %) | 0 sur 8 (0,0 %) | 73 sur 104 (70,2 %) |
| `scan|propre` | 0 sur 21 (0,0 %) | 191 sur 273 (70,0 %) | 0 sur 21 (0,0 %) | 167 sur 273 (61,2 %) |
| `support|natif` | 0 sur 30 (0,0 %) | 276 sur 390 (70,8 %) | 0 sur 30 (0,0 %) | 269 sur 390 (69,0 %) |
| `support|scanne` | 0 sur 30 (0,0 %) | 262 sur 390 (67,2 %) | 0 sur 30 (0,0 %) | 247 sur 390 (63,3 %) |

| Leurre choisi (dernière soumission) | Nombre |
|---|---|
| autre_date | 6 |
| barree | 10 |
| brouillon | 2 |
| consigne | 4 |
| contredite | 19 |
| essai | 13 |
| faute_saisie | 4 |
| preremplie | 5 |
| rectifiee_par_erratum | 2 |
| tableau_non_retenu | 2 |
| version_annulee | 1 |
| voisin | 15 |
