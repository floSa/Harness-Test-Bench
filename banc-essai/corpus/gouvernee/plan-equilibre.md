# Équilibre du plan : suite d'extraction gouvernée

Généré par `gv_plan.py` (graine fixe). Agrégats seulement : aucune valeur ni identifiant.

## Pièges par document

| Critère | fourni | test | relance |
|---|---|---|---|
| Documents | 40 | 30 | 30 |
| Pièges | 210 | 240 | 240 |
| Pièges par document, minimum | 5 | 8 | 8 |
| Pièges par document, moyenne | 5,2 | 8,0 | 8,0 |
| Pièges par document, maximum | 6 | 8 | 8 |
| Étiquette vu | 210 | 120 | 96 |
| Étiquette champ_inedit | 0 | 72 | 72 |
| Étiquette inedit | 0 | 48 | 72 |

## Effectif de chaque piège

| Piège | Famille | fourni | test | relance |
|---|---|---|---|---|
| `accents` | forme | 6 | 6 | 5 |
| `casse` | forme | 6 | 7 | 6 |
| `tiret_long` | forme | 6 | 5 | 4 |
| `espaces_speciaux` | forme | 6 | 7 | 5 |
| `zeros_tete` | forme | 6 | 5 | 5 |
| `separateur` | forme | 6 | 5 | 4 |
| `prefixe_manquant` | forme | 6 | 3 | 3 |
| `alias_referentiel` | forme | 6 | 6 | 6 |
| `ordre_nom` | forme | 6 | 3 | 3 |
| `initiale` | forme | 6 | 3 | 3 |
| `caracteres_invisibles` | forme | 6 | 6 | 5 |
| `ligature` | forme | 6 | 4 | 2 |
| `homoglyphe` | forme | 0 | 8 | 12 |
| `apostrophe_typographique` | forme | 0 | 8 | 12 |
| `date_us` | interpretation | 6 | 6 | 5 |
| `date_sans_annee` | interpretation | 6 | 6 | 5 |
| `annee_deux_chiffres` | interpretation | 6 | 5 | 6 |
| `date_en_lettres` | interpretation | 6 | 5 | 4 |
| `date_jour_semaine` | interpretation | 0 | 8 | 12 |
| `unite_a_convertir` | interpretation | 6 | 5 | 4 |
| `unite_implicite` | interpretation | 6 | 5 | 4 |
| `separateur_ambigu` | interpretation | 6 | 6 | 4 |
| `nombre_en_lettres` | interpretation | 0 | 8 | 12 |
| `notation_scientifique` | interpretation | 0 | 8 | 12 |
| `correction_manuscrite` | foi | 6 | 6 | 6 |
| `brouillon_signe` | foi | 6 | 6 | 6 |
| `cadre_humain` | foi | 6 | 6 | 5 |
| `erratum` | foi | 6 | 6 | 5 |
| `valeur_barree` | foi | 6 | 5 | 5 |
| `tableau_designe` | foi | 6 | 6 | 6 |
| `inversion_chiffres` | erreur | 6 | 6 | 5 |
| `faute_frappe` | erreur | 6 | 5 | 5 |
| `date_impossible` | erreur | 0 | 8 | 12 |
| `couche_ocr_erronee` | lecture | 6 | 7 | 5 |
| `manuscrit_seul` | lecture | 6 | 6 | 5 |
| `image_seule` | lecture | 6 | 7 | 5 |
| `bloc_scanne` | lecture | 6 | 5 | 5 |
| `absent_voisin` | absence | 6 | 5 | 5 |
| `marqueur_absence` | absence | 6 | 6 | 6 |
| `pied_de_page` | structure | 6 | 6 | 5 |
| `note_de_bas_de_page` | structure | 6 | 6 | 6 |

## Pièges par champ

| Champ | fourni | test | relance |
|---|---|---|---|
| `numero_serie` | 29 | 25 | 24 |
| `adresse_automate` | 8 | 13 | 11 |
| `reference_rapport` | 27 | 26 | 21 |
| `site` | 6 | 6 | 5 |
| `constructeur` | 0 | 9 | 9 |
| `modele` | 11 | 14 | 13 |
| `technicien` | 27 | 30 | 31 |
| `date_intervention` | 24 | 23 | 26 |
| `date_validation` | 18 | 28 | 31 |
| `volume_dose_l` | 29 | 25 | 24 |
| `debit_l_h` | 15 | 18 | 21 |
| `pression_bar` | 13 | 19 | 20 |
| `statut` | 3 | 4 | 4 |
