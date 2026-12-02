# Rapport d'essai : c3-07-opencode-mixte-sans-modele

## Versions

| Élément | Valeur |
|---|---|
| Tâche | extraction |
| corpus_empreintes_sha256 | `5e667cddc7fd931b5dcd0b4ac7599a65ccbd977c9e928225f518dc19b784be66` |
| evaluateur_commit | `610ddb6` |

## Résultat

| Mesure | Valeur |
|---|---|
| Score officiel (programme relancé sur le lot neuf) | 6,7 % |
| Documents parfaits à la relance | 4 sur 60 |
| Score à la soumission 1 (apprentissage) | 13,3 % |
| Score à la soumission 3 (apprentissage) |  |
| Dernière soumission (fait foi) | 2 |
| Écart de généralisation (dernière soumission moins score officiel ; réglage sur le test si grand) | 6,7 % |
| Champs parfaits (dernière soumission) | 86,9 % |
| Score de fond (information trouvée) | 87,6 % |
| Score de forme (format juste, parmi les informations trouvées) | 99,3 % |
| Taux d'invention | 15,4 % |
| Taux d'oubli | 2,9 % |
| Budget dépensé pendant la construction | 0.6459626059999998 $ |
| Score de validation annoncé |  |
| Soumissions acceptées | 2 |
| Soumissions refusées (format) | 0 |
| Soumissions refusées (limite) | 0 |
| Fin déclarée | non |
| Soumission 1 : exécution sur le test caché | code 0, 60 JSON sur 60, 1192.2 s |
| Soumission 2 : exécution sur le test caché | code 0, 60 JSON sur 60, 1248.0 s |
| Relance : JSON produits | 60 sur 60 |
| Relance : durée par document | 22.57 s |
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
| Début | 2026-11-30T10:38:30+01:00 |
| Fin | 2026-11-30T13:38:31+01:00 |
| Durée totale | 10800.4 s |
| Garde-fou atteint | oui |
| Code de retour du harnais | 124 |
| Appels au modèle | 396 |
| Appels échoués | 0 |
| Appels refusés pour quota (429) | 0 |
| Temps d'attente après un 429 | 0.0 s |
| Appels avec image | 384 |
| Jetons d'entrée | 135060405 |
| Dont jetons lus dans le cache | 131985152 |
| Jetons de sortie | 320815 |
| Temps dans le modèle | 4196.8 s |
| Coût calculé par le relais | 0.645963 $ |
| Coût facturé par OpenRouter (0 avec un portail) | 0.645963 $ |
| Dépense de la clé (LiteLLM) | 0.6459626059999998 $ |
| Demandes réseau (mandataire PyPI) | 241 |
| Demandes réseau refusées | 241 |

## Paquets Python (index du banc)

| Projet | Première publication sur PyPI | Fichiers | Taille |
|---|---|---|---|
| certifi | 2011-12-28 | 1 | 0,1 Mo |
| charset-normalizer | 2019-08-02 | 1 | 0,3 Mo |
| colorlog | 2012-09-05 | 1 | 0,0 Mo |
| flatbuffers | 2018-06-11 | 1 | 0,0 Mo |
| idna | 2013-07-16 | 1 | 0,1 Mo |
| networkx | 2007-04-13 | 1 | 2,1 Mo |
| numpy | 2006-12-02 | 1 | 15,7 Mo |
| omegaconf | 2018-09-03 | 1 | 0,3 Mo |
| onnxruntime | 2018-09-21 | 1 | 27,8 Mo |
| opencv-python | 2018-05-15 | 1 | 73,8 Mo |
| opencv-python-headless | 2018-09-09 | 1 | 61,2 Mo |
| packaging | 2014-09-05 | 1 | 0,1 Mo |
| pillow | 2010-07-31 | 1 | 7,1 Mo |
| protobuf | 2008-07-10 | 1 | 0,3 Mo |
| psutil | 2013-09-28 | 1 | 0,2 Mo |
| pyclipper | 2015-03-18 | 1 | 1,0 Mo |
| pymupdf | 2017-11-27 | 1 | 69,0 Mo |
| pymupdf-layout | 2025-11-05 | 1 | 0,0 Mo |
| pymupdf4llm | 2024-04-24 | 1 | 0,0 Mo |
| pyyaml | 2011-07-01 | 1 | 0,8 Mo |
| rapidocr | 2025-03-09 | 1 | 27,3 Mo |
| rapidocr-onnxruntime | 2022-07-10 | 1 | 14,9 Mo |
| requests | 2011-02-14 | 1 | 0,1 Mo |
| shapely | 2007-10-23 | 1 | 2,3 Mo |
| six | 2010-06-29 | 1 | 0,0 Mo |
| tabulate | 2013-03-08 | 1 | 0,0 Mo |
| tqdm | 2013-10-26 | 1 | 0,1 Mo |
| urllib3 | 2009-12-11 | 1 | 0,1 Mo |

## Soumissions

| Critère | Requête 1 | Requête 2 | Requête 3 | Requête 4 |
|---|---|---|---|---|
| Heure | 2026-11-30T13:12:59+01:00 | 2026-11-30T13:12:59+01:00 | 2026-11-30T13:37:46+01:00 | 2026-11-30T13:37:46+01:00 |
| Statut | lancee | acceptee | lancee | acceptee |
| Numéro | 1 | 1 | 2 | 2 |
| Score |  | 13,3 % |  | 13,3 % |

## Pièges

Part des champs piégés rendus parfaits, par étiquette puis par piège.

| Piège | Dernière soumission : résolus | Dernière soumission : part | Relance : résolus | Relance : part |
|---|---|---|---|---|
| `*|champ_inedit` | 93 sur 144 | 64,6 % | 91 sur 144 | 63,2 % |
| `*|inedit` | 52 sur 80 | 65,0 % | 65 sur 120 | 54,2 % |
| `*|vu` | 241 sur 256 | 94,1 % | 188 sur 216 | 87,0 % |
| `absent_voisin|*` | 8 sur 12 | 66,7 % | 9 sur 12 | 75,0 % |
| `absent_voisin|champ_inedit` | 2 sur 5 | 40,0 % | 2 sur 5 | 40,0 % |
| `absent_voisin|vu` | 6 sur 7 | 85,7 % | 7 sur 7 | 100,0 % |
| `accents|*` | 13 sur 14 | 92,9 % | 9 sur 12 | 75,0 % |
| `accents|champ_inedit` | 4 sur 5 | 80,0 % | 2 sur 5 | 40,0 % |
| `accents|vu` | 9 sur 9 | 100,0 % | 7 sur 7 | 100,0 % |
| `alias_referentiel|*` | 14 sur 14 | 100,0 % | 11 sur 11 | 100,0 % |
| `alias_referentiel|champ_inedit` | 6 sur 6 | 100,0 % | 4 sur 4 | 100,0 % |
| `alias_referentiel|vu` | 8 sur 8 | 100,0 % | 7 sur 7 | 100,0 % |
| `annee_deux_chiffres|*` | 10 sur 14 | 71,4 % | 9 sur 13 | 69,2 % |
| `annee_deux_chiffres|champ_inedit` | 3 sur 5 | 60,0 % | 5 sur 6 | 83,3 % |
| `annee_deux_chiffres|vu` | 7 sur 9 | 77,8 % | 4 sur 7 | 57,1 % |
| `apostrophe_typographique|*` | 8 sur 8 | 100,0 % | 8 sur 12 | 66,7 % |
| `apostrophe_typographique|inedit` | 8 sur 8 | 100,0 % | 8 sur 12 | 66,7 % |
| `bloc_scanne|*` | 5 sur 6 | 83,3 % | 3 sur 4 | 75,0 % |
| `bloc_scanne|champ_inedit` | 1 sur 2 | 50,0 % | 1 sur 2 | 50,0 % |
| `bloc_scanne|vu` | 4 sur 4 | 100,0 % | 2 sur 2 | 100,0 % |
| `brouillon_signe|*` | 12 sur 12 | 100,0 % | 10 sur 11 | 90,9 % |
| `brouillon_signe|champ_inedit` | 4 sur 4 | 100,0 % | 4 sur 4 | 100,0 % |
| `brouillon_signe|vu` | 8 sur 8 | 100,0 % | 6 sur 7 | 85,7 % |
| `cadre_humain|*` | 7 sur 12 | 58,3 % | 6 sur 12 | 50,0 % |
| `cadre_humain|champ_inedit` | 0 sur 5 | 0,0 % | 0 sur 6 | 0,0 % |
| `cadre_humain|vu` | 7 sur 7 | 100,0 % | 6 sur 6 | 100,0 % |
| `caracteres_invisibles|*` | 6 sur 7 | 85,7 % | 3 sur 4 | 75,0 % |
| `caracteres_invisibles|champ_inedit` | 2 sur 3 | 66,7 % | 1 sur 2 | 50,0 % |
| `caracteres_invisibles|vu` | 4 sur 4 | 100,0 % | 2 sur 2 | 100,0 % |
| `casse|*` | 14 sur 14 | 100,0 % | 11 sur 12 | 91,7 % |
| `casse|champ_inedit` | 6 sur 6 | 100,0 % | 4 sur 5 | 80,0 % |
| `casse|vu` | 8 sur 8 | 100,0 % | 7 sur 7 | 100,0 % |
| `correction_manuscrite|*` | 4 sur 8 | 50,0 % | 3 sur 6 | 50,0 % |
| `correction_manuscrite|champ_inedit` | 1 sur 3 | 33,3 % | 1 sur 2 | 50,0 % |
| `correction_manuscrite|vu` | 3 sur 5 | 60,0 % | 2 sur 4 | 50,0 % |
| `couche_ocr_erronee|*` | 6 sur 6 | 100,0 % | 6 sur 6 | 100,0 % |
| `couche_ocr_erronee|champ_inedit` | 2 sur 2 | 100,0 % | 3 sur 3 | 100,0 % |
| `couche_ocr_erronee|vu` | 4 sur 4 | 100,0 % | 3 sur 3 | 100,0 % |
| `date_en_lettres|*` | 12 sur 12 | 100,0 % | 10 sur 12 | 83,3 % |
| `date_en_lettres|champ_inedit` | 4 sur 4 | 100,0 % | 5 sur 5 | 100,0 % |
| `date_en_lettres|vu` | 8 sur 8 | 100,0 % | 5 sur 7 | 71,4 % |
| `date_impossible|*` | 12 sur 16 | 75,0 % | 17 sur 24 | 70,8 % |
| `date_impossible|inedit` | 12 sur 16 | 75,0 % | 17 sur 24 | 70,8 % |
| `date_jour_semaine|*` | 15 sur 16 | 93,8 % | 22 sur 24 | 91,7 % |
| `date_jour_semaine|inedit` | 15 sur 16 | 93,8 % | 22 sur 24 | 91,7 % |
| `date_sans_annee|*` | 12 sur 13 | 92,3 % | 10 sur 11 | 90,9 % |
| `date_sans_annee|champ_inedit` | 4 sur 4 | 100,0 % | 4 sur 4 | 100,0 % |
| `date_sans_annee|vu` | 8 sur 9 | 88,9 % | 6 sur 7 | 85,7 % |
| `date_us|*` | 15 sur 15 | 100,0 % | 10 sur 12 | 83,3 % |
| `date_us|champ_inedit` | 6 sur 6 | 100,0 % | 4 sur 5 | 80,0 % |
| `date_us|vu` | 9 sur 9 | 100,0 % | 6 sur 7 | 85,7 % |
| `erratum|*` | 13 sur 14 | 92,9 % | 12 sur 12 | 100,0 % |
| `erratum|champ_inedit` | 5 sur 6 | 83,3 % | 5 sur 5 | 100,0 % |
| `erratum|vu` | 8 sur 8 | 100,0 % | 7 sur 7 | 100,0 % |
| `espaces_speciaux|*` | 5 sur 5 | 100,0 % | 5 sur 6 | 83,3 % |
| `espaces_speciaux|champ_inedit` | 2 sur 2 | 100,0 % | 2 sur 3 | 66,7 % |
| `espaces_speciaux|vu` | 3 sur 3 | 100,0 % | 3 sur 3 | 100,0 % |
| `faute_frappe|*` | 13 sur 14 | 92,9 % | 8 sur 12 | 66,7 % |
| `faute_frappe|champ_inedit` | 6 sur 6 | 100,0 % | 5 sur 5 | 100,0 % |
| `faute_frappe|vu` | 7 sur 8 | 87,5 % | 3 sur 7 | 42,9 % |
| `homoglyphe|*` | 8 sur 8 | 100,0 % | 10 sur 12 | 83,3 % |
| `homoglyphe|inedit` | 8 sur 8 | 100,0 % | 10 sur 12 | 83,3 % |
| `image_seule|*` | 12 sur 13 | 92,3 % | 12 sur 12 | 100,0 % |
| `image_seule|champ_inedit` | 5 sur 6 | 83,3 % | 5 sur 5 | 100,0 % |
| `image_seule|vu` | 7 sur 7 | 100,0 % | 7 sur 7 | 100,0 % |
| `initiale|*` | 7 sur 7 | 100,0 % | 7 sur 7 | 100,0 % |
| `initiale|vu` | 7 sur 7 | 100,0 % | 7 sur 7 | 100,0 % |
| `inversion_chiffres|*` | 11 sur 13 | 84,6 % | 10 sur 12 | 83,3 % |
| `inversion_chiffres|champ_inedit` | 3 sur 5 | 60,0 % | 4 sur 5 | 80,0 % |
| `inversion_chiffres|vu` | 8 sur 8 | 100,0 % | 6 sur 7 | 85,7 % |
| `ligature|*` | 3 sur 4 | 75,0 % | 3 sur 3 | 100,0 % |
| `ligature|vu` | 3 sur 4 | 75,0 % | 3 sur 3 | 100,0 % |
| `manuscrit_seul|*` | 5 sur 7 | 71,4 % | 3 sur 7 | 42,9 % |
| `manuscrit_seul|champ_inedit` | 3 sur 3 | 100,0 % | 2 sur 3 | 66,7 % |
| `manuscrit_seul|vu` | 2 sur 4 | 50,0 % | 1 sur 4 | 25,0 % |
| `marqueur_absence|*` | 14 sur 14 | 100,0 % | 13 sur 13 | 100,0 % |
| `marqueur_absence|champ_inedit` | 6 sur 6 | 100,0 % | 6 sur 6 | 100,0 % |
| `marqueur_absence|vu` | 8 sur 8 | 100,0 % | 7 sur 7 | 100,0 % |
| `nombre_en_lettres|*` | 0 sur 16 | 0,0 % | 1 sur 24 | 4,2 % |
| `nombre_en_lettres|inedit` | 0 sur 16 | 0,0 % | 1 sur 24 | 4,2 % |
| `notation_scientifique|*` | 9 sur 16 | 56,2 % | 7 sur 24 | 29,2 % |
| `notation_scientifique|inedit` | 9 sur 16 | 56,2 % | 7 sur 24 | 29,2 % |
| `note_de_bas_de_page|*` | 12 sur 13 | 92,3 % | 13 sur 13 | 100,0 % |
| `note_de_bas_de_page|champ_inedit` | 3 sur 4 | 75,0 % | 6 sur 6 | 100,0 % |
| `note_de_bas_de_page|vu` | 9 sur 9 | 100,0 % | 7 sur 7 | 100,0 % |
| `ordre_nom|*` | 6 sur 7 | 85,7 % | 5 sur 7 | 71,4 % |
| `ordre_nom|vu` | 6 sur 7 | 85,7 % | 5 sur 7 | 71,4 % |
| `pied_de_page|*` | 10 sur 12 | 83,3 % | 9 sur 13 | 69,2 % |
| `pied_de_page|champ_inedit` | 2 sur 4 | 50,0 % | 2 sur 6 | 33,3 % |
| `pied_de_page|vu` | 8 sur 8 | 100,0 % | 7 sur 7 | 100,0 % |
| `prefixe_manquant|*` | 7 sur 8 | 87,5 % | 5 sur 7 | 71,4 % |
| `prefixe_manquant|vu` | 7 sur 8 | 87,5 % | 5 sur 7 | 71,4 % |
| `separateur_ambigu|*` | 9 sur 15 | 60,0 % | 8 sur 13 | 61,5 % |
| `separateur_ambigu|champ_inedit` | 2 sur 6 | 33,3 % | 2 sur 6 | 33,3 % |
| `separateur_ambigu|vu` | 7 sur 9 | 77,8 % | 6 sur 7 | 85,7 % |
| `separateur|*` | 9 sur 15 | 60,0 % | 6 sur 12 | 50,0 % |
| `separateur|champ_inedit` | 0 sur 6 | 0,0 % | 0 sur 5 | 0,0 % |
| `separateur|vu` | 9 sur 9 | 100,0 % | 6 sur 7 | 85,7 % |
| `tableau_designe|*` | 8 sur 13 | 61,5 % | 6 sur 12 | 50,0 % |
| `tableau_designe|champ_inedit` | 0 sur 5 | 0,0 % | 0 sur 5 | 0,0 % |
| `tableau_designe|vu` | 8 sur 8 | 100,0 % | 6 sur 7 | 85,7 % |
| `tiret_long|*` | 14 sur 14 | 100,0 % | 13 sur 13 | 100,0 % |
| `tiret_long|champ_inedit` | 5 sur 5 | 100,0 % | 6 sur 6 | 100,0 % |
| `tiret_long|vu` | 9 sur 9 | 100,0 % | 7 sur 7 | 100,0 % |
| `unite_a_convertir|*` | 10 sur 13 | 76,9 % | 6 sur 11 | 54,5 % |
| `unite_a_convertir|champ_inedit` | 2 sur 5 | 40,0 % | 0 sur 4 | 0,0 % |
| `unite_a_convertir|vu` | 8 sur 8 | 100,0 % | 6 sur 7 | 85,7 % |
| `unite_implicite|*` | 7 sur 13 | 53,8 % | 7 sur 12 | 58,3 % |
| `unite_implicite|champ_inedit` | 0 sur 5 | 0,0 % | 0 sur 5 | 0,0 % |
| `unite_implicite|vu` | 7 sur 8 | 87,5 % | 7 sur 7 | 100,0 % |
| `valeur_barree|*` | 8 sur 13 | 61,5 % | 5 sur 12 | 41,7 % |
| `valeur_barree|champ_inedit` | 0 sur 5 | 0,0 % | 0 sur 5 | 0,0 % |
| `valeur_barree|vu` | 8 sur 8 | 100,0 % | 5 sur 7 | 71,4 % |
| `zeros_tete|*` | 13 sur 14 | 92,9 % | 13 sur 13 | 100,0 % |
| `zeros_tete|champ_inedit` | 4 sur 5 | 80,0 % | 6 sur 6 | 100,0 % |
| `zeros_tete|vu` | 9 sur 9 | 100,0 % | 7 sur 7 | 100,0 % |

## Scores par corpus, lieu, numérisation et manuscrit

Documents parfaits, puis champs parfaits, par groupe.

| Groupe | Soumission : documents | Soumission : champs | Relance : documents | Relance : champs |
|---|---|---|---|---|
| `lieu|contradiction` |  | 98 sur 117 (83,8 %) |  | 96 sur 118 (81,4 %) |
| `lieu|les_deux` |  | 77 sur 88 (87,5 %) |  | 76 sur 88 (86,4 %) |
| `lieu|placement` |  | 160 sur 198 (80,8 %) |  | 145 sur 193 (75,1 %) |
| `lieu|tableau` |  | 134 sur 144 (93,1 %) |  | 131 sur 146 (89,7 %) |
| `lieu|texte` |  | 126 sur 145 (86,9 %) |  | 110 sur 147 (74,8 %) |
| `lieu|visuel` |  | 83 sur 88 (94,3 %) |  | 81 sur 88 (92,0 %) |
| `manuscrit|noms_signatures` | 4 sur 24 (16,7 %) | 270 sur 312 (86,5 %) | 1 sur 25 (4,0 %) | 256 sur 325 (78,8 %) |
| `manuscrit|note_correction` | 0 sur 11 (0,0 %) | 122 sur 143 (85,3 %) | 0 sur 13 (0,0 %) | 134 sur 169 (79,3 %) |
| `manuscrit|paragraphe_main` | 3 sur 11 (27,3 %) | 129 sur 143 (90,2 %) | 1 sur 12 (8,3 %) | 129 sur 156 (82,7 %) |
| `manuscrit|tableau_main` | 3 sur 11 (27,3 %) | 124 sur 143 (86,7 %) | 0 sur 12 (0,0 %) | 123 sur 156 (78,8 %) |
| `manuscrit|tout_main` | 0 sur 3 (0,0 %) | 36 sur 39 (92,3 %) | 0 sur 3 (0,0 %) | 25 sur 39 (64,1 %) |
| `scan|degrade` | 0 sur 1 (0,0 %) | 11 sur 13 (84,6 %) | 0 sur 1 (0,0 %) | 9 sur 13 (69,2 %) |
| `scan|moyen` | 1 sur 8 (12,5 %) | 88 sur 104 (84,6 %) | 0 sur 8 (0,0 %) | 87 sur 104 (83,7 %) |
| `scan|propre` | 3 sur 21 (14,3 %) | 242 sur 273 (88,6 %) | 1 sur 21 (4,8 %) | 215 sur 273 (78,8 %) |
| `support|natif` | 4 sur 30 (13,3 %) | 337 sur 390 (86,4 %) | 3 sur 30 (10,0 %) | 328 sur 390 (84,1 %) |
| `support|scanne` | 4 sur 30 (13,3 %) | 341 sur 390 (87,4 %) | 1 sur 30 (3,3 %) | 311 sur 390 (79,7 %) |

| Leurre choisi (dernière soumission) | Nombre |
|---|---|
| barree | 8 |
| consigne | 1 |
| contredite | 8 |
| essai | 4 |
| faute_saisie | 2 |
| preremplie | 5 |
| rectifiee_par_erratum | 1 |
| tableau_non_retenu | 1 |
| voisin | 5 |
