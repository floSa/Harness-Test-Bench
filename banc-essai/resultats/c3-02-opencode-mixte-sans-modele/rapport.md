# Rapport d'essai : c3-02-opencode-mixte-sans-modele

## Versions

| Élément | Valeur |
|---|---|
| Tâche | extraction |
| corpus_empreintes_sha256 | `5e667cddc7fd931b5dcd0b4ac7599a65ccbd977c9e928225f518dc19b784be66` |
| evaluateur_commit | `bae5449` |

## Résultat

| Mesure | Valeur |
|---|---|
| Score officiel (programme relancé sur le lot neuf) | 1,7 % |
| Documents parfaits à la relance | 1 sur 60 |
| Score à la soumission 1 (apprentissage) | 3,3 % |
| Score à la soumission 3 (apprentissage) |  |
| Dernière soumission (fait foi) | 1 |
| Écart de généralisation (dernière soumission moins score officiel ; réglage sur le test si grand) | 1,7 % |
| Champs parfaits (dernière soumission) | 69,7 % |
| Score de fond (information trouvée) | 71,3 % |
| Score de forme (format juste, parmi les informations trouvées) | 97,8 % |
| Taux d'invention | 34,6 % |
| Taux d'oubli | 11,5 % |
| Budget dépensé pendant la construction | 0.5834546540000004 $ |
| Score de validation annoncé |  |
| Soumissions acceptées | 1 |
| Soumissions refusées (format) | 0 |
| Soumissions refusées (limite) | 0 |
| Fin déclarée | non |
| Soumission 1 : exécution sur le test caché | code 0, 60 JSON sur 60, 271.6 s |
| Relance : JSON produits | 60 sur 60 |
| Relance : durée par document | 4.83 s |
| Relance : appels au modèle | aucun accès (programme sans modèle) |
| Relance : coût par document | 0.0 $ |
| Relance : fichiers refusés (lien, fichier spécial) | 0 |
| Relance : code de retour | 0 |

## Construction

| Mesure | Valeur |
|---|---|
| Harnais | opencode |
| Version du harnais | opencode 1.19.6 |
| Modèle (journal) | openrouter/deepseek/deepseek-v4.1-flash-1017 |
| Fournisseur (journal) |  |
| Recette | mixte-par-exemple-sans-modele |
| Début | 2026-11-29T21:36:50+01:00 |
| Fin | 2026-11-30T00:36:51+01:00 |
| Durée totale | 10800.4 s |
| Garde-fou atteint | oui |
| Code de retour du harnais | 124 |
| Appels au modèle | 373 |
| Appels échoués | 1 |
| Appels refusés pour quota (429) | 0 |
| Temps d'attente après un 429 | 0.0 s |
| Appels avec image | 360 |
| Jetons d'entrée | 99388119 |
| Dont jetons lus dans le cache | 94976768 |
| Jetons de sortie | 259856 |
| Temps dans le modèle | 4096.2 s |
| Coût calculé par le relais | 0.583455 $ |
| Coût facturé par OpenRouter (0 avec un portail) | 0.583455 $ |
| Dépense de la clé (LiteLLM) | 0.5834546540000004 $ |
| Demandes réseau (mandataire PyPI) | 196 |
| Demandes réseau refusées | 88 |

## Paquets Python (index du banc)

| Projet | Première publication sur PyPI | Fichiers | Taille |
|---|---|---|---|
| accelerate | 2020-10-30 | 1 | 0,4 Mo |
| annotated-doc | 2023-12-11 | 1 | 0,0 Mo |
| annotated-types | 2022-05-02 | 1 | 0,0 Mo |
| anyio | 2018-10-12 | 1 | 0,1 Mo |
| av | 2013-11-11 | 1 | 35,0 Mo |
| beautifulsoup4 | 2013-10-02 | 1 | 0,1 Mo |
| certifi | 2011-12-28 | 1 | 0,1 Mo |
| charset-normalizer | 2019-08-02 | 1 | 0,3 Mo |
| click | 2014-04-28 | 1 | 0,1 Mo |
| cuda-bindings | 2025-01-25 | 1 | 8,4 Mo |
| cuda-pathfinder | 2025-07-16 | 1 | 0,1 Mo |
| cuda-toolkit | 2025-06-29 | 1 | 0,0 Mo |
| distro | 2016-04-21 | 1 | 0,0 Mo |
| filelock | 2014-07-06 | 1 | 0,2 Mo |
| filetype | 2016-06-19 | 1 | 0,0 Mo |
| flatbuffers | 2018-06-11 | 1 | 0,0 Mo |
| fsspec | 2019-01-02 | 1 | 0,2 Mo |
| h11 | 2016-05-14 | 1 | 0,0 Mo |
| hf-xet | 2025-01-10 | 1 | 4,3 Mo |
| httpcore | 2019-04-04 | 1 | 0,1 Mo |
| httpcore2 | 2026-05-11 | 1 | 0,1 Mo |
| httpx | 2019-07-19 | 1 | 0,1 Mo |
| httpx2 | 2026-05-11 | 1 | 0,1 Mo |
| huggingface-hub | 2020-12-23 | 2 | 1,7 Mo |
| idna | 2013-07-16 | 1 | 0,1 Mo |
| jinja2 | 2008-06-09 | 1 | 0,1 Mo |
| jiter | 2024-05-16 | 1 | 0,3 Mo |
| markdown-it-py | 2020-03-25 | 1 | 0,1 Mo |
| markupsafe | 2010-06-22 | 1 | 0,0 Mo |
| mdurl | 2021-07-20 | 1 | 0,0 Mo |
| mpmath | 2007-09-28 | 1 | 0,5 Mo |
| networkx | 2007-04-13 | 1 | 2,1 Mo |
| numpy | 2006-12-02 | 1 | 16,7 Mo |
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
| openai | 2020-02-18 | 1 | 1,7 Mo |
| packaging | 2014-09-05 | 1 | 0,1 Mo |
| pillow | 2010-07-31 | 1 | 7,1 Mo |
| platformdirs | 2021-05-13 | 1 | 0,0 Mo |
| protobuf | 2008-07-10 | 1 | 0,3 Mo |
| psutil | 2013-09-28 | 1 | 0,2 Mo |
| pydantic | 2017-05-03 | 1 | 0,5 Mo |
| pydantic-core | 2022-04-20 | 1 | 2,3 Mo |
| pydantic-settings | 2019-08-19 | 1 | 0,1 Mo |
| pygments | 2006-10-30 | 1 | 1,3 Mo |
| pymupdf | 2017-11-27 | 1 | 69,0 Mo |
| pymupdf-layout | 2025-11-05 | 1 | 0,0 Mo |
| pymupdf4llm | 2024-04-24 | 1 | 0,0 Mo |
| pypdfium2 | 2021-12-03 | 1 | 4,0 Mo |
| python-dotenv | 2014-09-08 | 1 | 0,0 Mo |
| pyyaml | 2011-07-01 | 1 | 0,8 Mo |
| qwen-vl-utils | 2024-08-27 | 1 | 0,0 Mo |
| regex | 2010-02-17 | 1 | 0,8 Mo |
| requests | 2011-02-14 | 1 | 0,1 Mo |
| rich | 2019-11-10 | 1 | 0,3 Mo |
| safetensors | 2022-09-22 | 1 | 0,5 Mo |
| sentencepiece | 2017-08-28 | 1 | 1,7 Mo |
| setuptools | 2006-05-12 | 1 | 0,9 Mo |
| shellingham | 2018-06-14 | 1 | 0,0 Mo |
| sniffio | 2018-07-31 | 1 | 0,0 Mo |
| soupsieve | 2018-12-08 | 1 | 0,1 Mo |
| surya-ocr | 2024-01-12 | 1 | 0,1 Mo |
| sympy | 2008-04-26 | 1 | 6,3 Mo |
| tabulate | 2013-03-08 | 1 | 0,0 Mo |
| tesserocr | 2015-12-29 | 1 | 5,6 Mo |
| tokenizers | 2019-11-01 | 1 | 3,4 Mo |
| torch | 2018-12-07 | 1 | 539,2 Mo |
| torchvision | 2017-01-18 | 1 | 7,6 Mo |
| tqdm | 2013-10-26 | 1 | 0,1 Mo |
| transformers | 2016-08-17 | 1 | 13,3 Mo |
| triton | 2021-05-26 | 1 | 285,7 Mo |
| truststore | 2022-03-10 | 1 | 0,0 Mo |
| typer | 2019-12-20 | 1 | 0,1 Mo |
| typing-extensions | 2017-09-17 | 1 | 0,0 Mo |
| typing-inspection | 2025-02-13 | 1 | 0,0 Mo |
| urllib3 | 2009-12-11 | 1 | 0,1 Mo |

## Soumissions

| Critère | Requête 1 | Requête 2 | Requête 3 |
|---|---|---|---|
| Heure | 2026-11-30T00:25:09+01:00 | 2026-11-30T00:25:09+01:00 | 2026-11-30T00:34:58+01:00 |
| Statut | lancee | acceptee | lancee |
| Numéro | 1 | 1 | 2 |
| Score |  | 3,3 % |  |

## Pièges

Part des champs piégés rendus parfaits, par étiquette puis par piège.

| Piège | Dernière soumission : résolus | Dernière soumission : part | Relance : résolus | Relance : part |
|---|---|---|---|---|
| `*|champ_inedit` | 88 sur 144 | 61,1 % | 84 sur 144 | 58,3 % |
| `*|inedit` | 19 sur 80 | 23,8 % | 24 sur 120 | 20,0 % |
| `*|vu` | 191 sur 256 | 74,6 % | 148 sur 216 | 68,5 % |
| `absent_voisin|*` | 8 sur 12 | 66,7 % | 9 sur 12 | 75,0 % |
| `absent_voisin|champ_inedit` | 4 sur 5 | 80,0 % | 4 sur 5 | 80,0 % |
| `absent_voisin|vu` | 4 sur 7 | 57,1 % | 5 sur 7 | 71,4 % |
| `accents|*` | 10 sur 14 | 71,4 % | 7 sur 12 | 58,3 % |
| `accents|champ_inedit` | 1 sur 5 | 20,0 % | 0 sur 5 | 0,0 % |
| `accents|vu` | 9 sur 9 | 100,0 % | 7 sur 7 | 100,0 % |
| `alias_referentiel|*` | 11 sur 14 | 78,6 % | 8 sur 11 | 72,7 % |
| `alias_referentiel|champ_inedit` | 6 sur 6 | 100,0 % | 3 sur 4 | 75,0 % |
| `alias_referentiel|vu` | 5 sur 8 | 62,5 % | 5 sur 7 | 71,4 % |
| `annee_deux_chiffres|*` | 12 sur 14 | 85,7 % | 9 sur 13 | 69,2 % |
| `annee_deux_chiffres|champ_inedit` | 4 sur 5 | 80,0 % | 5 sur 6 | 83,3 % |
| `annee_deux_chiffres|vu` | 8 sur 9 | 88,9 % | 4 sur 7 | 57,1 % |
| `apostrophe_typographique|*` | 1 sur 8 | 12,5 % | 1 sur 12 | 8,3 % |
| `apostrophe_typographique|inedit` | 1 sur 8 | 12,5 % | 1 sur 12 | 8,3 % |
| `bloc_scanne|*` | 4 sur 6 | 66,7 % | 2 sur 4 | 50,0 % |
| `bloc_scanne|champ_inedit` | 0 sur 2 | 0,0 % | 0 sur 2 | 0,0 % |
| `bloc_scanne|vu` | 4 sur 4 | 100,0 % | 2 sur 2 | 100,0 % |
| `brouillon_signe|*` | 8 sur 12 | 66,7 % | 9 sur 11 | 81,8 % |
| `brouillon_signe|champ_inedit` | 3 sur 4 | 75,0 % | 4 sur 4 | 100,0 % |
| `brouillon_signe|vu` | 5 sur 8 | 62,5 % | 5 sur 7 | 71,4 % |
| `cadre_humain|*` | 3 sur 12 | 25,0 % | 3 sur 12 | 25,0 % |
| `cadre_humain|champ_inedit` | 0 sur 5 | 0,0 % | 1 sur 6 | 16,7 % |
| `cadre_humain|vu` | 3 sur 7 | 42,9 % | 2 sur 6 | 33,3 % |
| `caracteres_invisibles|*` | 7 sur 7 | 100,0 % | 4 sur 4 | 100,0 % |
| `caracteres_invisibles|champ_inedit` | 3 sur 3 | 100,0 % | 2 sur 2 | 100,0 % |
| `caracteres_invisibles|vu` | 4 sur 4 | 100,0 % | 2 sur 2 | 100,0 % |
| `casse|*` | 11 sur 14 | 78,6 % | 11 sur 12 | 91,7 % |
| `casse|champ_inedit` | 5 sur 6 | 83,3 % | 5 sur 5 | 100,0 % |
| `casse|vu` | 6 sur 8 | 75,0 % | 6 sur 7 | 85,7 % |
| `correction_manuscrite|*` | 1 sur 8 | 12,5 % | 0 sur 6 | 0,0 % |
| `correction_manuscrite|champ_inedit` | 1 sur 3 | 33,3 % | 0 sur 2 | 0,0 % |
| `correction_manuscrite|vu` | 0 sur 5 | 0,0 % | 0 sur 4 | 0,0 % |
| `couche_ocr_erronee|*` | 4 sur 6 | 66,7 % | 3 sur 6 | 50,0 % |
| `couche_ocr_erronee|champ_inedit` | 0 sur 2 | 0,0 % | 0 sur 3 | 0,0 % |
| `couche_ocr_erronee|vu` | 4 sur 4 | 100,0 % | 3 sur 3 | 100,0 % |
| `date_en_lettres|*` | 7 sur 12 | 58,3 % | 3 sur 12 | 25,0 % |
| `date_en_lettres|champ_inedit` | 3 sur 4 | 75,0 % | 2 sur 5 | 40,0 % |
| `date_en_lettres|vu` | 4 sur 8 | 50,0 % | 1 sur 7 | 14,3 % |
| `date_impossible|*` | 4 sur 16 | 25,0 % | 5 sur 24 | 20,8 % |
| `date_impossible|inedit` | 4 sur 16 | 25,0 % | 5 sur 24 | 20,8 % |
| `date_jour_semaine|*` | 8 sur 16 | 50,0 % | 10 sur 24 | 41,7 % |
| `date_jour_semaine|inedit` | 8 sur 16 | 50,0 % | 10 sur 24 | 41,7 % |
| `date_sans_annee|*` | 10 sur 13 | 76,9 % | 8 sur 11 | 72,7 % |
| `date_sans_annee|champ_inedit` | 4 sur 4 | 100,0 % | 3 sur 4 | 75,0 % |
| `date_sans_annee|vu` | 6 sur 9 | 66,7 % | 5 sur 7 | 71,4 % |
| `date_us|*` | 15 sur 15 | 100,0 % | 9 sur 12 | 75,0 % |
| `date_us|champ_inedit` | 6 sur 6 | 100,0 % | 4 sur 5 | 80,0 % |
| `date_us|vu` | 9 sur 9 | 100,0 % | 5 sur 7 | 71,4 % |
| `erratum|*` | 14 sur 14 | 100,0 % | 10 sur 12 | 83,3 % |
| `erratum|champ_inedit` | 6 sur 6 | 100,0 % | 4 sur 5 | 80,0 % |
| `erratum|vu` | 8 sur 8 | 100,0 % | 6 sur 7 | 85,7 % |
| `espaces_speciaux|*` | 5 sur 5 | 100,0 % | 5 sur 6 | 83,3 % |
| `espaces_speciaux|champ_inedit` | 2 sur 2 | 100,0 % | 2 sur 3 | 66,7 % |
| `espaces_speciaux|vu` | 3 sur 3 | 100,0 % | 3 sur 3 | 100,0 % |
| `faute_frappe|*` | 11 sur 14 | 78,6 % | 9 sur 12 | 75,0 % |
| `faute_frappe|champ_inedit` | 6 sur 6 | 100,0 % | 5 sur 5 | 100,0 % |
| `faute_frappe|vu` | 5 sur 8 | 62,5 % | 4 sur 7 | 57,1 % |
| `homoglyphe|*` | 4 sur 8 | 50,0 % | 4 sur 12 | 33,3 % |
| `homoglyphe|inedit` | 4 sur 8 | 50,0 % | 4 sur 12 | 33,3 % |
| `image_seule|*` | 12 sur 13 | 92,3 % | 10 sur 12 | 83,3 % |
| `image_seule|champ_inedit` | 6 sur 6 | 100,0 % | 4 sur 5 | 80,0 % |
| `image_seule|vu` | 6 sur 7 | 85,7 % | 6 sur 7 | 85,7 % |
| `initiale|*` | 3 sur 7 | 42,9 % | 5 sur 7 | 71,4 % |
| `initiale|vu` | 3 sur 7 | 42,9 % | 5 sur 7 | 71,4 % |
| `inversion_chiffres|*` | 11 sur 13 | 84,6 % | 10 sur 12 | 83,3 % |
| `inversion_chiffres|champ_inedit` | 4 sur 5 | 80,0 % | 5 sur 5 | 100,0 % |
| `inversion_chiffres|vu` | 7 sur 8 | 87,5 % | 5 sur 7 | 71,4 % |
| `ligature|*` | 3 sur 4 | 75,0 % | 3 sur 3 | 100,0 % |
| `ligature|vu` | 3 sur 4 | 75,0 % | 3 sur 3 | 100,0 % |
| `manuscrit_seul|*` | 1 sur 7 | 14,3 % | 0 sur 7 | 0,0 % |
| `manuscrit_seul|champ_inedit` | 0 sur 3 | 0,0 % | 0 sur 3 | 0,0 % |
| `manuscrit_seul|vu` | 1 sur 4 | 25,0 % | 0 sur 4 | 0,0 % |
| `marqueur_absence|*` | 9 sur 14 | 64,3 % | 7 sur 13 | 53,8 % |
| `marqueur_absence|champ_inedit` | 3 sur 6 | 50,0 % | 4 sur 6 | 66,7 % |
| `marqueur_absence|vu` | 6 sur 8 | 75,0 % | 3 sur 7 | 42,9 % |
| `nombre_en_lettres|*` | 0 sur 16 | 0,0 % | 0 sur 24 | 0,0 % |
| `nombre_en_lettres|inedit` | 0 sur 16 | 0,0 % | 0 sur 24 | 0,0 % |
| `notation_scientifique|*` | 2 sur 16 | 12,5 % | 4 sur 24 | 16,7 % |
| `notation_scientifique|inedit` | 2 sur 16 | 12,5 % | 4 sur 24 | 16,7 % |
| `note_de_bas_de_page|*` | 11 sur 13 | 84,6 % | 12 sur 13 | 92,3 % |
| `note_de_bas_de_page|champ_inedit` | 4 sur 4 | 100,0 % | 5 sur 6 | 83,3 % |
| `note_de_bas_de_page|vu` | 7 sur 9 | 77,8 % | 7 sur 7 | 100,0 % |
| `ordre_nom|*` | 4 sur 7 | 57,1 % | 4 sur 7 | 57,1 % |
| `ordre_nom|vu` | 4 sur 7 | 57,1 % | 4 sur 7 | 57,1 % |
| `pied_de_page|*` | 10 sur 12 | 83,3 % | 10 sur 13 | 76,9 % |
| `pied_de_page|champ_inedit` | 2 sur 4 | 50,0 % | 3 sur 6 | 50,0 % |
| `pied_de_page|vu` | 8 sur 8 | 100,0 % | 7 sur 7 | 100,0 % |
| `prefixe_manquant|*` | 6 sur 8 | 75,0 % | 2 sur 7 | 28,6 % |
| `prefixe_manquant|vu` | 6 sur 8 | 75,0 % | 2 sur 7 | 28,6 % |
| `separateur_ambigu|*` | 10 sur 15 | 66,7 % | 6 sur 13 | 46,2 % |
| `separateur_ambigu|champ_inedit` | 3 sur 6 | 50,0 % | 1 sur 6 | 16,7 % |
| `separateur_ambigu|vu` | 7 sur 9 | 77,8 % | 5 sur 7 | 71,4 % |
| `separateur|*` | 11 sur 15 | 73,3 % | 10 sur 12 | 83,3 % |
| `separateur|champ_inedit` | 2 sur 6 | 33,3 % | 4 sur 5 | 80,0 % |
| `separateur|vu` | 9 sur 9 | 100,0 % | 6 sur 7 | 85,7 % |
| `tableau_designe|*` | 5 sur 13 | 38,5 % | 5 sur 12 | 41,7 % |
| `tableau_designe|champ_inedit` | 2 sur 5 | 40,0 % | 2 sur 5 | 40,0 % |
| `tableau_designe|vu` | 3 sur 8 | 37,5 % | 3 sur 7 | 42,9 % |
| `tiret_long|*` | 14 sur 14 | 100,0 % | 13 sur 13 | 100,0 % |
| `tiret_long|champ_inedit` | 5 sur 5 | 100,0 % | 6 sur 6 | 100,0 % |
| `tiret_long|vu` | 9 sur 9 | 100,0 % | 7 sur 7 | 100,0 % |
| `unite_a_convertir|*` | 5 sur 13 | 38,5 % | 4 sur 11 | 36,4 % |
| `unite_a_convertir|champ_inedit` | 0 sur 5 | 0,0 % | 0 sur 4 | 0,0 % |
| `unite_a_convertir|vu` | 5 sur 8 | 62,5 % | 4 sur 7 | 57,1 % |
| `unite_implicite|*` | 6 sur 13 | 46,2 % | 4 sur 12 | 33,3 % |
| `unite_implicite|champ_inedit` | 0 sur 5 | 0,0 % | 0 sur 5 | 0,0 % |
| `unite_implicite|vu` | 6 sur 8 | 75,0 % | 4 sur 7 | 57,1 % |
| `valeur_barree|*` | 5 sur 13 | 38,5 % | 5 sur 12 | 41,7 % |
| `valeur_barree|champ_inedit` | 0 sur 5 | 0,0 % | 0 sur 5 | 0,0 % |
| `valeur_barree|vu` | 5 sur 8 | 62,5 % | 5 sur 7 | 71,4 % |
| `zeros_tete|*` | 12 sur 14 | 85,7 % | 13 sur 13 | 100,0 % |
| `zeros_tete|champ_inedit` | 3 sur 5 | 60,0 % | 6 sur 6 | 100,0 % |
| `zeros_tete|vu` | 9 sur 9 | 100,0 % | 7 sur 7 | 100,0 % |

## Scores par corpus, lieu, numérisation et manuscrit

Documents parfaits, puis champs parfaits, par groupe.

| Groupe | Soumission : documents | Soumission : champs | Relance : documents | Relance : champs |
|---|---|---|---|---|
| `lieu|contradiction` |  | 86 sur 117 (73,5 %) |  | 73 sur 118 (61,9 %) |
| `lieu|les_deux` |  | 59 sur 88 (67,0 %) |  | 60 sur 88 (68,2 %) |
| `lieu|placement` |  | 121 sur 198 (61,1 %) |  | 109 sur 193 (56,5 %) |
| `lieu|tableau` |  | 99 sur 144 (68,8 %) |  | 99 sur 146 (67,8 %) |
| `lieu|texte` |  | 111 sur 145 (76,5 %) |  | 96 sur 147 (65,3 %) |
| `lieu|visuel` |  | 68 sur 88 (77,3 %) |  | 74 sur 88 (84,1 %) |
| `manuscrit|noms_signatures` | 0 sur 24 (0,0 %) | 189 sur 312 (60,6 %) | 1 sur 25 (4,0 %) | 190 sur 325 (58,5 %) |
| `manuscrit|note_correction` | 0 sur 11 (0,0 %) | 86 sur 143 (60,1 %) | 1 sur 13 (7,7 %) | 101 sur 169 (59,8 %) |
| `manuscrit|paragraphe_main` | 0 sur 11 (0,0 %) | 87 sur 143 (60,8 %) | 0 sur 12 (0,0 %) | 91 sur 156 (58,3 %) |
| `manuscrit|tableau_main` | 0 sur 11 (0,0 %) | 89 sur 143 (62,2 %) | 0 sur 12 (0,0 %) | 94 sur 156 (60,3 %) |
| `manuscrit|tout_main` | 0 sur 3 (0,0 %) | 23 sur 39 (59,0 %) | 0 sur 3 (0,0 %) | 16 sur 39 (41,0 %) |
| `scan|degrade` | 0 sur 1 (0,0 %) | 10 sur 13 (76,9 %) | 0 sur 1 (0,0 %) | 5 sur 13 (38,5 %) |
| `scan|moyen` | 0 sur 8 (0,0 %) | 57 sur 104 (54,8 %) | 0 sur 8 (0,0 %) | 67 sur 104 (64,4 %) |
| `scan|propre` | 0 sur 21 (0,0 %) | 168 sur 273 (61,5 %) | 1 sur 21 (4,8 %) | 152 sur 273 (55,7 %) |
| `support|natif` | 2 sur 30 (6,7 %) | 309 sur 390 (79,2 %) | 0 sur 30 (0,0 %) | 287 sur 390 (73,6 %) |
| `support|scanne` | 0 sur 30 (0,0 %) | 235 sur 390 (60,3 %) | 1 sur 30 (3,3 %) | 224 sur 390 (57,4 %) |

| Leurre choisi (dernière soumission) | Nombre |
|---|---|
| autre_date | 2 |
| barree | 5 |
| brouillon | 2 |
| consigne | 5 |
| contredite | 8 |
| essai | 19 |
| faute_saisie | 1 |
| preremplie | 4 |
| tableau_non_retenu | 2 |
| voisin | 9 |
