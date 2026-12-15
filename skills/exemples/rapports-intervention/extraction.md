# Problème d'extraction

<!-- Exemple : rapports d'intervention du banc (corpus public de rapports fictifs). -->

## Contexte

Rapports d'intervention en PDF sur des machines de remplissage et de dosage, en français ou en anglais.
Les valeurs extraites alimentent la base de données de l'entreprise : la valeur attendue est celle qui
fait foi, écrite exactement au format de la base.

## Réglages

- enregistrements : un par document

## Consignes générales

- Les codes de site et de constructeur sont ceux des référentiels (`sites.csv`, `constructeurs.csv`).
- Valeur absente du document : null.

## Champs

| nom | définition | type | précision | critique | consigne de sortie | où le trouver |
|---|---|---|---|---|---|---|
| numero_serie | numéro de série de l'équipement contrôlé | texte | | oui | `AAA-0000-C` : préfixe du constructeur en majuscules, 4 chiffres, chiffre de contrôle (Luhn sur les 4 chiffres), tirets courts | |
| adresse_automate | adresse IP de l'automate de l'équipement | texte | | non | `NNN.NNN.NNN.NNN` : 4 octets sur 3 chiffres | |
| reference_rapport | référence du rapport en vigueur | texte | | oui | `CCC-AAAA-NNNN` : code d'intervention en majuscules sans accent, année, numéro sur 4 chiffres | |
| site | site du client où l'équipement est installé | texte | | oui | code du site dans `sites.csv` | |
| constructeur | fabricant de l'équipement contrôlé | texte | | non | code du constructeur dans `constructeurs.csv` | |
| modele | modèle de l'équipement contrôlé | texte | | non | famille en majuscules, une espace, numéro | |
| technicien | technicien responsable de l'intervention, côté prestataire | texte | | non | `NOM Prénom` : nom en majuscules sans accent, prénom avec ses accents | |
| date_intervention | jour de l'intervention sur site | date | | oui | `AAAA-MM-JJ` | |
| date_validation | date de l'approbation finale du rapport | date | | non | `AAAA-MM-JJ` | |
| volume_dose_l | dose moyenne mesurée après réglage | nombre | 3 | non | nombre JSON en litres, 3 décimales au plus | |
| debit_l_h | débit mesuré après réglage | nombre | 0 | non | nombre JSON entier en litres par heure | |
| pression_bar | pression de service mesurée après réglage | nombre | 2 | non | nombre JSON en bar, 2 décimales au plus | |
| statut | décision finale sur l'équipement | texte | | oui | `CONFORME`, `NON_CONFORME` ou `A_REVOIR` | |
