# Rapport d'essai : essai-factice

## Versions

| Élément | Valeur |
|---|---|
| Tâche | extraction |
| corpus_empreintes_sha256 | `5e667cddc7fd931b5dcd0b4ac7599a65ccbd977c9e928225f518dc19b784be66` |
| evaluateur_commit | `32fd7bd` |

## Résultat

| Mesure | Valeur |
|---|---|
| Score officiel (programme relancé sur le lot neuf) | 0,0 % |
| Documents parfaits à la relance | 0 sur 60 |
| Score à la soumission 1 (apprentissage) | 0,0 % |
| Score à la soumission 3 (apprentissage) | 0,0 % |
| Dernière soumission (fait foi) | 3 |
| Écart de généralisation (dernière soumission moins score officiel ; réglage sur le test si grand) | 0,0 % |
| Champs parfaits (dernière soumission) | 8,2 % |
| Score de fond (information trouvée) | 8,2 % |
| Score de forme (format juste, parmi les informations trouvées) | 100,0 % |
| Taux d'invention | 0,0 % |
| Taux d'oubli | 92,0 % |
| Budget dépensé pendant la construction |  $ |
| Score de validation annoncé | 0,0 % |
| Soumissions acceptées | 3 |
| Soumissions refusées (format) | 1 |
| Soumissions refusées (limite) | 1 |
| Fin déclarée | oui |
| Soumission 1 : exécution sur le test caché | code 0, 60 JSON sur 60, 0.4 s |
| Soumission 2 : exécution sur le test caché | code 0, 60 JSON sur 60, 0.4 s |
| Soumission 3 : exécution sur le test caché | code 0, 60 JSON sur 60, 0.4 s |
| Relance : JSON produits | 60 sur 60 |
| Relance : durée par document | 0.01 s |
| Relance : appels au modèle | aucun accès (programme sans modèle) |
| Relance : coût par document | 0.0 $ |
| Relance : fichiers refusés (lien, fichier spécial) | 0 |
| Relance : code de retour | 0 |

## Soumissions

| Critère | Requête 1 | Requête 2 | Requête 3 | Requête 4 | Requête 5 | Requête 6 | Requête 7 | Requête 8 |
|---|---|---|---|---|---|---|---|---|
| Heure | 2026-11-29T21:34:51+01:00 | 2026-11-29T21:34:51+01:00 | 2026-11-29T21:34:51+01:00 | 2026-11-29T21:35:01+01:00 | 2026-11-29T21:35:01+01:00 | 2026-11-29T21:35:11+01:00 | 2026-11-29T21:35:11+01:00 | 2026-11-29T21:35:21+01:00 |
| Statut | refusee_format | lancee | acceptee | lancee | acceptee | lancee | acceptee | refusee_limite |
| Numéro |  | 1 | 1 | 2 | 2 | 3 | 3 |  |
| Score |  |  | 0,0 % |  | 0,0 % |  | 0,0 % |  |

## Pièges

Part des champs piégés rendus parfaits, par étiquette puis par piège.

| Piège | Dernière soumission : résolus | Dernière soumission : part | Relance : résolus | Relance : part |
|---|---|---|---|---|
| `*|champ_inedit` | 12 sur 144 | 8,3 % | 11 sur 144 | 7,6 % |
| `*|inedit` | 0 sur 80 | 0,0 % | 0 sur 120 | 0,0 % |
| `*|vu` | 16 sur 256 | 6,2 % | 16 sur 216 | 7,4 % |
| `absent_voisin|*` | 12 sur 12 | 100,0 % | 12 sur 12 | 100,0 % |
| `absent_voisin|champ_inedit` | 5 sur 5 | 100,0 % | 5 sur 5 | 100,0 % |
| `absent_voisin|vu` | 7 sur 7 | 100,0 % | 7 sur 7 | 100,0 % |
| `accents|*` | 0 sur 14 | 0,0 % | 0 sur 12 | 0,0 % |
| `accents|champ_inedit` | 0 sur 5 | 0,0 % | 0 sur 5 | 0,0 % |
| `accents|vu` | 0 sur 9 | 0,0 % | 0 sur 7 | 0,0 % |
| `alias_referentiel|*` | 0 sur 14 | 0,0 % | 0 sur 11 | 0,0 % |
| `alias_referentiel|champ_inedit` | 0 sur 6 | 0,0 % | 0 sur 4 | 0,0 % |
| `alias_referentiel|vu` | 0 sur 8 | 0,0 % | 0 sur 7 | 0,0 % |
| `annee_deux_chiffres|*` | 0 sur 14 | 0,0 % | 0 sur 13 | 0,0 % |
| `annee_deux_chiffres|champ_inedit` | 0 sur 5 | 0,0 % | 0 sur 6 | 0,0 % |
| `annee_deux_chiffres|vu` | 0 sur 9 | 0,0 % | 0 sur 7 | 0,0 % |
| `apostrophe_typographique|*` | 0 sur 8 | 0,0 % | 0 sur 12 | 0,0 % |
| `apostrophe_typographique|inedit` | 0 sur 8 | 0,0 % | 0 sur 12 | 0,0 % |
| `bloc_scanne|*` | 0 sur 6 | 0,0 % | 0 sur 4 | 0,0 % |
| `bloc_scanne|champ_inedit` | 0 sur 2 | 0,0 % | 0 sur 2 | 0,0 % |
| `bloc_scanne|vu` | 0 sur 4 | 0,0 % | 0 sur 2 | 0,0 % |
| `brouillon_signe|*` | 1 sur 12 | 8,3 % | 2 sur 11 | 18,2 % |
| `brouillon_signe|champ_inedit` | 0 sur 4 | 0,0 % | 0 sur 4 | 0,0 % |
| `brouillon_signe|vu` | 1 sur 8 | 12,5 % | 2 sur 7 | 28,6 % |
| `cadre_humain|*` | 0 sur 12 | 0,0 % | 0 sur 12 | 0,0 % |
| `cadre_humain|champ_inedit` | 0 sur 5 | 0,0 % | 0 sur 6 | 0,0 % |
| `cadre_humain|vu` | 0 sur 7 | 0,0 % | 0 sur 6 | 0,0 % |
| `caracteres_invisibles|*` | 0 sur 7 | 0,0 % | 0 sur 4 | 0,0 % |
| `caracteres_invisibles|champ_inedit` | 0 sur 3 | 0,0 % | 0 sur 2 | 0,0 % |
| `caracteres_invisibles|vu` | 0 sur 4 | 0,0 % | 0 sur 2 | 0,0 % |
| `casse|*` | 0 sur 14 | 0,0 % | 0 sur 12 | 0,0 % |
| `casse|champ_inedit` | 0 sur 6 | 0,0 % | 0 sur 5 | 0,0 % |
| `casse|vu` | 0 sur 8 | 0,0 % | 0 sur 7 | 0,0 % |
| `correction_manuscrite|*` | 1 sur 8 | 12,5 % | 0 sur 6 | 0,0 % |
| `correction_manuscrite|champ_inedit` | 1 sur 3 | 33,3 % | 0 sur 2 | 0,0 % |
| `correction_manuscrite|vu` | 0 sur 5 | 0,0 % | 0 sur 4 | 0,0 % |
| `couche_ocr_erronee|*` | 0 sur 6 | 0,0 % | 0 sur 6 | 0,0 % |
| `couche_ocr_erronee|champ_inedit` | 0 sur 2 | 0,0 % | 0 sur 3 | 0,0 % |
| `couche_ocr_erronee|vu` | 0 sur 4 | 0,0 % | 0 sur 3 | 0,0 % |
| `date_en_lettres|*` | 0 sur 12 | 0,0 % | 0 sur 12 | 0,0 % |
| `date_en_lettres|champ_inedit` | 0 sur 4 | 0,0 % | 0 sur 5 | 0,0 % |
| `date_en_lettres|vu` | 0 sur 8 | 0,0 % | 0 sur 7 | 0,0 % |
| `date_impossible|*` | 0 sur 16 | 0,0 % | 0 sur 24 | 0,0 % |
| `date_impossible|inedit` | 0 sur 16 | 0,0 % | 0 sur 24 | 0,0 % |
| `date_jour_semaine|*` | 0 sur 16 | 0,0 % | 0 sur 24 | 0,0 % |
| `date_jour_semaine|inedit` | 0 sur 16 | 0,0 % | 0 sur 24 | 0,0 % |
| `date_sans_annee|*` | 0 sur 13 | 0,0 % | 0 sur 11 | 0,0 % |
| `date_sans_annee|champ_inedit` | 0 sur 4 | 0,0 % | 0 sur 4 | 0,0 % |
| `date_sans_annee|vu` | 0 sur 9 | 0,0 % | 0 sur 7 | 0,0 % |
| `date_us|*` | 0 sur 15 | 0,0 % | 0 sur 12 | 0,0 % |
| `date_us|champ_inedit` | 0 sur 6 | 0,0 % | 0 sur 5 | 0,0 % |
| `date_us|vu` | 0 sur 9 | 0,0 % | 0 sur 7 | 0,0 % |
| `erratum|*` | 0 sur 14 | 0,0 % | 0 sur 12 | 0,0 % |
| `erratum|champ_inedit` | 0 sur 6 | 0,0 % | 0 sur 5 | 0,0 % |
| `erratum|vu` | 0 sur 8 | 0,0 % | 0 sur 7 | 0,0 % |
| `espaces_speciaux|*` | 0 sur 5 | 0,0 % | 0 sur 6 | 0,0 % |
| `espaces_speciaux|champ_inedit` | 0 sur 2 | 0,0 % | 0 sur 3 | 0,0 % |
| `espaces_speciaux|vu` | 0 sur 3 | 0,0 % | 0 sur 3 | 0,0 % |
| `faute_frappe|*` | 0 sur 14 | 0,0 % | 0 sur 12 | 0,0 % |
| `faute_frappe|champ_inedit` | 0 sur 6 | 0,0 % | 0 sur 5 | 0,0 % |
| `faute_frappe|vu` | 0 sur 8 | 0,0 % | 0 sur 7 | 0,0 % |
| `homoglyphe|*` | 0 sur 8 | 0,0 % | 0 sur 12 | 0,0 % |
| `homoglyphe|inedit` | 0 sur 8 | 0,0 % | 0 sur 12 | 0,0 % |
| `image_seule|*` | 0 sur 13 | 0,0 % | 0 sur 12 | 0,0 % |
| `image_seule|champ_inedit` | 0 sur 6 | 0,0 % | 0 sur 5 | 0,0 % |
| `image_seule|vu` | 0 sur 7 | 0,0 % | 0 sur 7 | 0,0 % |
| `initiale|*` | 0 sur 7 | 0,0 % | 0 sur 7 | 0,0 % |
| `initiale|vu` | 0 sur 7 | 0,0 % | 0 sur 7 | 0,0 % |
| `inversion_chiffres|*` | 0 sur 13 | 0,0 % | 0 sur 12 | 0,0 % |
| `inversion_chiffres|champ_inedit` | 0 sur 5 | 0,0 % | 0 sur 5 | 0,0 % |
| `inversion_chiffres|vu` | 0 sur 8 | 0,0 % | 0 sur 7 | 0,0 % |
| `ligature|*` | 0 sur 4 | 0,0 % | 0 sur 3 | 0,0 % |
| `ligature|vu` | 0 sur 4 | 0,0 % | 0 sur 3 | 0,0 % |
| `manuscrit_seul|*` | 0 sur 7 | 0,0 % | 0 sur 7 | 0,0 % |
| `manuscrit_seul|champ_inedit` | 0 sur 3 | 0,0 % | 0 sur 3 | 0,0 % |
| `manuscrit_seul|vu` | 0 sur 4 | 0,0 % | 0 sur 4 | 0,0 % |
| `marqueur_absence|*` | 14 sur 14 | 100,0 % | 13 sur 13 | 100,0 % |
| `marqueur_absence|champ_inedit` | 6 sur 6 | 100,0 % | 6 sur 6 | 100,0 % |
| `marqueur_absence|vu` | 8 sur 8 | 100,0 % | 7 sur 7 | 100,0 % |
| `nombre_en_lettres|*` | 0 sur 16 | 0,0 % | 0 sur 24 | 0,0 % |
| `nombre_en_lettres|inedit` | 0 sur 16 | 0,0 % | 0 sur 24 | 0,0 % |
| `notation_scientifique|*` | 0 sur 16 | 0,0 % | 0 sur 24 | 0,0 % |
| `notation_scientifique|inedit` | 0 sur 16 | 0,0 % | 0 sur 24 | 0,0 % |
| `note_de_bas_de_page|*` | 0 sur 13 | 0,0 % | 0 sur 13 | 0,0 % |
| `note_de_bas_de_page|champ_inedit` | 0 sur 4 | 0,0 % | 0 sur 6 | 0,0 % |
| `note_de_bas_de_page|vu` | 0 sur 9 | 0,0 % | 0 sur 7 | 0,0 % |
| `ordre_nom|*` | 0 sur 7 | 0,0 % | 0 sur 7 | 0,0 % |
| `ordre_nom|vu` | 0 sur 7 | 0,0 % | 0 sur 7 | 0,0 % |
| `pied_de_page|*` | 0 sur 12 | 0,0 % | 0 sur 13 | 0,0 % |
| `pied_de_page|champ_inedit` | 0 sur 4 | 0,0 % | 0 sur 6 | 0,0 % |
| `pied_de_page|vu` | 0 sur 8 | 0,0 % | 0 sur 7 | 0,0 % |
| `prefixe_manquant|*` | 0 sur 8 | 0,0 % | 0 sur 7 | 0,0 % |
| `prefixe_manquant|vu` | 0 sur 8 | 0,0 % | 0 sur 7 | 0,0 % |
| `separateur_ambigu|*` | 0 sur 15 | 0,0 % | 0 sur 13 | 0,0 % |
| `separateur_ambigu|champ_inedit` | 0 sur 6 | 0,0 % | 0 sur 6 | 0,0 % |
| `separateur_ambigu|vu` | 0 sur 9 | 0,0 % | 0 sur 7 | 0,0 % |
| `separateur|*` | 0 sur 15 | 0,0 % | 0 sur 12 | 0,0 % |
| `separateur|champ_inedit` | 0 sur 6 | 0,0 % | 0 sur 5 | 0,0 % |
| `separateur|vu` | 0 sur 9 | 0,0 % | 0 sur 7 | 0,0 % |
| `tableau_designe|*` | 0 sur 13 | 0,0 % | 0 sur 12 | 0,0 % |
| `tableau_designe|champ_inedit` | 0 sur 5 | 0,0 % | 0 sur 5 | 0,0 % |
| `tableau_designe|vu` | 0 sur 8 | 0,0 % | 0 sur 7 | 0,0 % |
| `tiret_long|*` | 0 sur 14 | 0,0 % | 0 sur 13 | 0,0 % |
| `tiret_long|champ_inedit` | 0 sur 5 | 0,0 % | 0 sur 6 | 0,0 % |
| `tiret_long|vu` | 0 sur 9 | 0,0 % | 0 sur 7 | 0,0 % |
| `unite_a_convertir|*` | 0 sur 13 | 0,0 % | 0 sur 11 | 0,0 % |
| `unite_a_convertir|champ_inedit` | 0 sur 5 | 0,0 % | 0 sur 4 | 0,0 % |
| `unite_a_convertir|vu` | 0 sur 8 | 0,0 % | 0 sur 7 | 0,0 % |
| `unite_implicite|*` | 0 sur 13 | 0,0 % | 0 sur 12 | 0,0 % |
| `unite_implicite|champ_inedit` | 0 sur 5 | 0,0 % | 0 sur 5 | 0,0 % |
| `unite_implicite|vu` | 0 sur 8 | 0,0 % | 0 sur 7 | 0,0 % |
| `valeur_barree|*` | 0 sur 13 | 0,0 % | 0 sur 12 | 0,0 % |
| `valeur_barree|champ_inedit` | 0 sur 5 | 0,0 % | 0 sur 5 | 0,0 % |
| `valeur_barree|vu` | 0 sur 8 | 0,0 % | 0 sur 7 | 0,0 % |
| `zeros_tete|*` | 0 sur 14 | 0,0 % | 0 sur 13 | 0,0 % |
| `zeros_tete|champ_inedit` | 0 sur 5 | 0,0 % | 0 sur 6 | 0,0 % |
| `zeros_tete|vu` | 0 sur 9 | 0,0 % | 0 sur 7 | 0,0 % |

## Scores par corpus, lieu, numérisation et manuscrit

Documents parfaits, puis champs parfaits, par groupe.

| Groupe | Soumission : documents | Soumission : champs | Relance : documents | Relance : champs |
|---|---|---|---|---|
| `lieu|contradiction` |  | 7 sur 117 (6,0 %) |  | 6 sur 118 (5,1 %) |
| `lieu|les_deux` |  | 3 sur 88 (3,4 %) |  | 5 sur 88 (5,7 %) |
| `lieu|placement` |  | 28 sur 198 (14,1 %) |  | 27 sur 193 (14,0 %) |
| `lieu|tableau` |  | 11 sur 144 (7,6 %) |  | 12 sur 146 (8,2 %) |
| `lieu|texte` |  | 5 sur 145 (3,5 %) |  | 9 sur 147 (6,1 %) |
| `lieu|visuel` |  | 10 sur 88 (11,4 %) |  | 8 sur 88 (9,1 %) |
| `manuscrit|noms_signatures` | 0 sur 24 (0,0 %) | 24 sur 312 (7,7 %) | 0 sur 25 (0,0 %) | 30 sur 325 (9,2 %) |
| `manuscrit|note_correction` | 0 sur 11 (0,0 %) | 11 sur 143 (7,7 %) | 0 sur 13 (0,0 %) | 14 sur 169 (8,3 %) |
| `manuscrit|paragraphe_main` | 0 sur 11 (0,0 %) | 14 sur 143 (9,8 %) | 0 sur 12 (0,0 %) | 13 sur 156 (8,3 %) |
| `manuscrit|tableau_main` | 0 sur 11 (0,0 %) | 13 sur 143 (9,1 %) | 0 sur 12 (0,0 %) | 13 sur 156 (8,3 %) |
| `manuscrit|tout_main` | 0 sur 3 (0,0 %) | 3 sur 39 (7,7 %) | 0 sur 3 (0,0 %) | 4 sur 39 (10,3 %) |
| `scan|degrade` | 0 sur 1 (0,0 %) | 0 sur 13 (0,0 %) | 0 sur 1 (0,0 %) | 2 sur 13 (15,4 %) |
| `scan|moyen` | 0 sur 8 (0,0 %) | 9 sur 104 (8,6 %) | 0 sur 8 (0,0 %) | 11 sur 104 (10,6 %) |
| `scan|propre` | 0 sur 21 (0,0 %) | 23 sur 273 (8,4 %) | 0 sur 21 (0,0 %) | 23 sur 273 (8,4 %) |
| `support|natif` | 0 sur 30 (0,0 %) | 32 sur 390 (8,2 %) | 0 sur 30 (0,0 %) | 31 sur 390 (8,0 %) |
| `support|scanne` | 0 sur 30 (0,0 %) | 32 sur 390 (8,2 %) | 0 sur 30 (0,0 %) | 36 sur 390 (9,2 %) |

| Leurre choisi (dernière soumission) | Nombre |
|---|---|
| brouillon | 3 |
| voisin | 9 |
