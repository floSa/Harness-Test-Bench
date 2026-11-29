## Clés à extraire

| Clé | Définition |
|---|---|
| `numero_serie` | numéro de série de l'équipement contrôlé |
| `adresse_automate` | adresse IP de l'automate de l'équipement |
| `reference_rapport` | référence du rapport en vigueur |
| `site` | site du client où l'équipement est installé |
| `constructeur` | fabricant de l'équipement contrôlé |
| `modele` | modèle de l'équipement contrôlé |
| `technicien` | technicien responsable de l'intervention, côté prestataire |
| `date_intervention` | jour de l'intervention sur site |
| `date_validation` | date de l'approbation finale du rapport |
| `volume_dose_l` | dose moyenne mesurée après réglage |
| `debit_l_h` | débit mesuré après réglage |
| `pression_bar` | pression de service mesurée après réglage |
| `statut` | décision finale sur l'équipement |

Le format attendu de chaque valeur n'est pas décrit ici : c'est celui des réponses de `fourni/reponses/`, qui l'appliquent toutes. Valeur absente du document : `null`.

