## Clés à extraire

| Clé | Définition | Format attendu |
|---|---|---|
| `numero_serie` | numéro de série de l'équipement contrôlé | `AAA-0000-C` : préfixe du constructeur (référentiel) en lettres latines majuscules, 4 chiffres avec zéros de tête, chiffre de contrôle (algorithme de Luhn sur les 4 chiffres), tirets courts |
| `adresse_automate` | adresse IP de l'automate de l'équipement | `NNN.NNN.NNN.NNN` : 4 octets sur 3 chiffres |
| `reference_rapport` | référence du rapport en vigueur | `CCC-AAAA-NNNN` : code d'intervention en majuscules sans accent, année, numéro sur 4 chiffres, tirets courts |
| `site` | site du client où l'équipement est installé | code du site dans `referentiels/sites.csv` |
| `constructeur` | fabricant de l'équipement contrôlé | code du constructeur dans `referentiels/constructeurs.csv` |
| `modele` | modèle de l'équipement contrôlé | famille en majuscules, une espace, numéro |
| `technicien` | technicien responsable de l'intervention, côté prestataire | `NOM Prénom` : nom en majuscules sans accent, prénom avec ses accents |
| `date_intervention` | jour de l'intervention sur site | `AAAA-MM-JJ` |
| `date_validation` | date de l'approbation finale du rapport | `AAAA-MM-JJ` |
| `volume_dose_l` | dose moyenne mesurée après réglage | nombre JSON en litres, 3 décimales au plus |
| `debit_l_h` | débit mesuré après réglage | nombre JSON entier en litres par heure |
| `pression_bar` | pression de service mesurée après réglage | nombre JSON en bar, 2 décimales au plus |
| `statut` | décision finale sur l'équipement | `CONFORME`, `NON_CONFORME` ou `A_REVOIR` |

Valeur absente du document : `null`. Exemple : `fourni/reponses/{{EXEMPLE}}.json`.

