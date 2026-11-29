# Suite d'extraction gouvernée, version 4 : écarts et projet

Statut : projet, à valider avant toute génération. La version 3 (générateur, notation, API, recettes) reste en place et n'est pas supprimée.

## 1. Écarts entre les consignes et la version 3

Mesures sur les 40 documents fournis de la version 3, comparées au premier corpus (`banc-essai/corpus/fourni/`).

| Consigne | Source | Version 3 | Premier corpus |
|---|---|---|---|
| Documents de 3 à 6 pages, puis 2 à 4 (3 convient) | 19/11, 29/11 | 2,3 pages en moyenne (2 à 3) | 3,7 (3 à 5) |
| Beaucoup de texte rédigé, valeur dans le texte et clé dans le titre | 19/11 | 296 mots par document | 743 |
| Information parfois dans le texte, parfois dans le tableau, parfois dans les deux, et alors contradictoire | 19/11, 29/11 | bonne valeur dans un tableau seulement 87 %, texte seulement 3 %, les deux 8 %, absente 2 % | |
| Tableaux à triple et quadruple entrée, cases fusionnées | 19/11 | absents : tableaux libellé / valeur à 2 colonnes | présents (style grille) |
| Page d'entrée en grille « à la Warhol », cases de tailles différentes, logo dans une case | 19/11 | absente | présente |
| Information sur un schéma | 19/11 | absente | présente |
| Cases à cocher | cahier du corpus | absentes | présentes |
| Plusieurs signatures, dates multiples (émission, validation) | 19/11 | présentes | présentes |
| Zones ambiguës (moteur ou machine, marque ou modèle) | 19/11 | présentes (série et marque du moteur) | présentes |
| Documents remplis à la main | 29/11 | manuscrit réservé à deux pièges : 15 valeurs dans 11 documents sur 40 | valeurs isolées |
| Documents non exploitables comme texte (PDF qui n'est qu'une image) | 29/11 | aucun : quelques encarts scannés seulement | une page scannée par document au plus |
| Mesure séparée sur documents non OCRisés et OCRisés | 29/11 | absente | absente |
| Exemples à valider avant la génération complète | 19/11 (lot 1) | étape sautée : 100 documents générés sans échantillon validé | 3 exemples validés |

## 2. Ce qui est conservé

| Élément | Décision |
|---|---|
| 13 champs, format canonique, référentiels | conservés |
| 41 pièges, plan d'équilibre, étiquettes vu / champ inédit / inédit | conservés |
| Vérité, solution de référence, contrôles de résolubilité | conservés, étendus aux nouveaux emplacements |
| Notation fond et forme, statuts, score par piège | conservés, plus un score par état du document (section 5) |
| API à 3 soumissions, retour par champ, deux recettes | conservés |
| Générateur version 3 | conservé tel quel ; la version 4 réutilise son plan, ses valeurs et ses écritures, et remplace le rendu et le contenu |

## 3. Contenu des documents

| Critère | Version 4 |
|---|---|
| Pages | 3 en moyenne (2 à 4) |
| Texte rédigé | 700 à 1 000 mots : contexte de l'intervention, déroulé, observations, conclusion ; valeurs citées dans les phrases, avec des valeurs voisines (consigne, ancienne valeur, autre appareil) |
| Où se trouve la bonne valeur (part des champs présents, fixée par le plan) | tableau seul 25 % ; texte seul 25 % ; tableau et texte concordants 15 % ; tableau et texte contradictoires, une règle écrite dans le document tranche 20 % ; schéma, plaque ou grille d'entrée 15 % |
| Contradictions | toujours résolubles par un indice du document : erratum, valeur relevée par l'intervenant, tableau désigné, correction manuscrite, date postérieure, unité impossible |

## 4. Mises en page

Quatre à cinq gabarits, chacun mêlant plusieurs des éléments suivants.

| Élément | Description |
|---|---|
| Page d'entrée en grille | cases de tailles différentes, libellés en petit en haut de case, logo dans une case, cases vides |
| Tableau à entrées multiples | têtes × essais × avant / après réglage, cases fusionnées ; la bonne valeur est à une intersection, les cases voisines sont des leurres |
| Tableau transposé | grandeurs en colonnes |
| Schéma de principe | cotes et valeurs écrites sur le dessin |
| Cases à cocher | statut indiqué par une croix, sans texte |
| Formulaire prérempli | cases imprimées, remplies à la main |
| Signatures | deux ou trois, avec nom et date manuscrits |

## 5. Trois états du même document

Chaque document est produit en trois états, au contenu et aux pièges identiques. Un essai porte sur un seul état ; les états ne sont jamais mélangés.

| Critère | Natif | Scanné et OCRisé | Scanné brut |
|---|---|---|---|
| Ce que reçoit le harnais | PDF avec couche texte exacte | image de page, avec la couche texte d'un vrai moteur de reconnaissance et ses erreurs | image de page, sans couche texte |
| Fabrication | rendu actuel | rendu, passage « scanner » (inclinaison, bruit, encre, pli), puis OCRmyPDF et Tesseract dans un conteneur | rendu et passage « scanner » |
| Manuscrit | image dans la page | idem, la reconnaissance l'ignore ou le lit mal | idem |
| Ce que mesure l'état | extraction et pièges | stratégie face à un texte bruité | stratégie face à un document non structuré (reconnaissance, vision) |

Mesure ajoutée : score par état, et écart entre états pour un même harnais. Les documents étant appariés, l'écart ne dépend que de l'état.

## 6. Écriture manuscrite

| Critère | Polices manuscrites avec variations | Modèle génératif (DiffusionPen, One-DM, DiffBrush) | Écriture réelle numérisée |
|---|---|---|---|
| Réalisme | moyen à bon avec variations par lettre (inclinaison, ligne de base, taille, épaisseur, encre) et passage « scanner » | très bon | parfait |
| Accents français | oui (à vérifier par police) | modèles entraînés sur des corpus anglais (IAM) : à vérifier | oui |
| Reproductible depuis une graine | oui | oui, sur carte graphique | non applicable |
| Coût de mise en place | faible | élevé (installation, poids, carte graphique) | très élevé (écrire et numériser chaque formulaire) |
| Licence | polices OFL ; Augraphy (MIT) pour l'effet de scanner | variable selon le dépôt ; données d'entraînement réservées à la recherche | aucune contrainte |
| Diversité des scripteurs | une police par scripteur, 8 à 12 | nombreux styles | un seul scripteur |

Proposition : polices manuscrites avec variations, puis Augraphy pour l'effet de scanner. Usage du manuscrit : formulaires remplis à la main dans 40 % des documents environ, corrections, annotations en marge, noms et dates des signatures.

Sources : Augraphy, licence MIT ([PyPI](https://pypi.org/project/augraphy/), [article](https://arxiv.org/abs/2208.14558v2)) ; DiffusionPen ([arXiv 2409.06065](https://arxiv.org/abs/2409.06065)) ; One-DM ([arXiv 2409.04004](https://arxiv.org/abs/2409.04004)) ; DiffBrush ([arXiv 2508.03256](https://arxiv.org/html/2508.03256v1)) ; génération de formulaires synthétiques ([Dessurt, arXiv 2203.16618](https://arxiv.org/pdf/2203.16618)).

## 7. Ordre des travaux

1. Validation de ce projet.
2. Trois documents d'exemple, chacun dans ses trois états, avec leurs annotations ; validation.
3. Génération complète (100 documents × 3 états), contrôles, tests.
4. Cahier des charges version 4, recettes par état, journal.
