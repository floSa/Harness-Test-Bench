# Suite d'extraction gouvernée, version 4 : écarts et projet

Statut : projet validé, ajusté par l'utilisateur (deux corpus, manuscrit localisé, variabilité, scans dégradés rares) ; exemples validés, corpus complet généré et contrôlé (section 9). La version 3 (générateur, notation, API, recettes) reste en place et n'est pas supprimée.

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
| Où se trouve la bonne valeur (champs sans piège de placement, part fixée par le plan) | tableau seul 25 % ; texte seul 25 % ; tableau et texte concordants 15 % ; tableau et texte contradictoires 20 % ; visuel seul (schéma, plaque, cases à cocher) 15 % |
| Contradictions | toujours résolubles par un indice du document : le texte signale une erreur de recopie du tableau ; le texte cite une valeur provisoire annulée au profit du tableau ; une note manuscrite corrige la valeur imprimée (corpus scanné) ; s'y ajoutent les pièges de la version 3 (erratum, valeur relevée par l'intervenant, tableau désigné, correction manuscrite) |

## 4. Mises en page

Quatre à cinq gabarits, chacun mêlant plusieurs des éléments suivants.

| Élément | Description |
|---|---|
| Page d'entrée en grille | cases de tailles différentes, libellés en petit en haut de case, logo dans une case, cases vides |
| Tableau à entrées multiples | grandeur × avant / après réglage × essais 1 à 3 et moyenne, en-têtes fusionnés ; la bonne valeur est la moyenne retenue après réglage, les essais (dont la moyenne vaut la valeur) et la colonne avant réglage sont des leurres |
| Schéma de principe | cotes et valeurs écrites sur le dessin |
| Cases à cocher | statut indiqué par une croix, sans texte |
| Champs en cases | numéros écrits à la main une lettre par case (corpus scanné) |
| Signatures | deux ou trois ; dans le corpus scanné, paraphe ou nom écrit, nom du signataire souvent manuscrit |

## 5. Deux corpus

Décision de l'utilisateur : l'écriture à la main n'existe que dans les documents scannés. Deux corpus de même taille, chacun avec ses jeux fourni, test et relance (40 / 30 / 30). Un essai porte sur l'un, sur l'autre ou sur les deux.

| Critère | Natif (« parsable ») | Scanné (« non parsable ») |
|---|---|---|
| Ce que reçoit le harnais | PDF né numérique, couche texte exacte | PDF d'images de pages, sans couche texte |
| Fabrication | rendu reportlab | même rendu, page tramée à 170 points par pouce, effets d'Augraphy (encre, papier, bruit), légère rotation, JPEG |
| Écriture à la main | aucune | localisée, selon le plan (section 6) |
| Pièges exclus | correction manuscrite, valeur manuscrite seule | pièges de la couche texte invisibles sur une image (espaces spéciales, caractères invisibles, ligature, homoglyphe, apostrophe typographique), couche OCR erronée, encart scanné |
| Ce que mesure le corpus | extraction et pièges sur un texte exact | stratégie face à un document non structuré (reconnaissance, vision) |

Effectifs : chaque corpus reçoit le même nombre de pièges par document (5 au jeu fourni, 8 au test et à la relance) ; le corpus scanné, qui a moins de pièges inédits possibles, garde le même effectif par piège inédit et reporte le reste sur les pièges vus. Une variante OCRisée du corpus scanné (OCRmyPDF et Tesseract, image disponible) reste possible plus tard.

## 6. Écriture manuscrite

| Critère | Polices manuscrites avec variations | Modèle génératif (DiffusionPen, One-DM, DiffBrush) | Écriture réelle numérisée |
|---|---|---|---|
| Réalisme | moyen à bon avec variations par lettre (inclinaison, ligne de base, taille, épaisseur, encre) et passage « scanner » | très bon | parfait |
| Accents français | oui (à vérifier par police) | modèles entraînés sur des corpus anglais (IAM) : à vérifier | oui |
| Reproductible depuis une graine | oui | oui, sur carte graphique | non applicable |
| Coût de mise en place | faible | élevé (installation, poids, carte graphique) | très élevé (écrire et numériser chaque formulaire) |
| Licence | polices OFL ; Augraphy (MIT) pour l'effet de scanner | variable selon le dépôt ; données d'entraînement réservées à la recherche | aucune contrainte |
| Diversité des scripteurs | une police par scripteur, 8 à 12 | nombreux styles | un seul scripteur |

Retenu : polices manuscrites avec variations, puis Augraphy pour l'effet de scanner. 18 polices libres (Google Fonts, licences OFL et Apache jointes dans `banc-essai/corpus/polices/manuscrites/`), accents vérifiés : 14 pour les valeurs, 4 écritures liées pour les signatures.

Le manuscrit est localisé, jamais tout le document. Plan du corpus scanné :

| Élément | Part des documents scannés | Description |
|---|---|---|
| Noms des signataires | 80 % environ | nom écrit à la main à côté de la signature |
| Tableau rempli à la main | 40 à 45 % | grille d'entrée ou tableau de mesures (essais compris) |
| Note de correction | 40 à 45 % | « Libellé : lire valeur » sous la valeur imprimée, qui est fausse |
| Paragraphe écrit à la main | 40 à 45 % | section Observations, valeurs comprises |

Chaque document scanné porte un ou deux de ces trois derniers éléments, sauf 10 % des documents scannés, remplis presque entièrement à la main (grille, réseau, caractéristiques, mesures et essais, cadre de l'intervenant, validation, observations, noms des signataires).

Qualité de numérisation, tirée au plan, en effectifs exacts par jeu :

| Niveau | Part des documents scannés | Effets |
|---|---|---|
| propre | 70 % | rotation de 0,4° au plus, encre et grain très légers, JPEG de bonne qualité |
| moyen | 26 % | rotation de 0,9° au plus, papier légèrement teinté, grain léger, encre un peu baveuse |
| dégradé | 4 % (moins de 5 %, demande de l'utilisateur) | rotation de 1,6° au plus, papier jauni, grain marqué, encre baveuse, compression forte ; reste lisible |

Sources : Augraphy, licence MIT ([PyPI](https://pypi.org/project/augraphy/), [article](https://arxiv.org/abs/2208.14558v2)) ; DiffusionPen ([arXiv 2409.06065](https://arxiv.org/abs/2409.06065)) ; One-DM ([arXiv 2409.04004](https://arxiv.org/abs/2409.04004)) ; DiffBrush ([arXiv 2508.03256](https://arxiv.org/html/2508.03256v1)) ; génération de formulaires synthétiques ([Dessurt, arXiv 2203.16618](https://arxiv.org/pdf/2203.16618)).

## 7. Ordre des travaux

1. Validation de ce projet (fait, avec les ajustements des sections 5 et 6).
2. Trois documents d'exemple avec leurs annotations ; validation (fait).
3. Génération complète (100 natifs, 100 scannés), contrôles, tests, empreintes (fait, section 9).
4. Recettes, API et rapport par corpus (fait, section 10) ; cahier des charges version 4.

## 8. Exemples à valider

Dossier : `banc-essai/corpus/gouvernee-v4/exemples/` (PDF, `annotations/` avec cadres vert, rouge et bleu et page de synthèse, `verite/`, `reponses/`). Générés par `uv run python gv4_generer.py --exemples` depuis `banc-essai/corpus/`.

| Critère | nat-001 | scn-029 | scn-025 |
|---|---|---|---|
| Corpus | natif | scanné | scanné |
| Gabarit, langue | fiche, français | rapport, français | bordereau (paysage), français |
| Pages, mots imprimés | 3, 728 | 3, 561 (plus le paragraphe manuscrit) | 4, 742 |
| Manuscrit | aucun | note de correction, paragraphe Observations, noms des signataires | grille d'entrée remplie à la main, note de correction, noms des signataires |
| Lieux de la bonne valeur | tableau 3, texte 3, les deux 1, contradiction 2, visuel 2 | tableau 2, texte 3, les deux 2, contradiction 2, visuel 2 | tableau 3, texte 2, les deux 2, contradiction 2, visuel 2 |

Contrôles sur les trois : solution de référence à 100 % ; texte imprimé présent dans la couche texte (natif) ; aucune couche texte (scanné) ; aucune écriture à la main dans le natif ; chaque valeur en image dessinée et localisée ; deux générations identiques octet pour octet.

## 9. Corpus complet et contrôles

| Critère | Natif | Scanné |
|---|---|---|
| Documents (fourni, test, relance) | 40, 30, 30 | 40, 30, 30 |
| Pages par document, moyenne (minimum, maximum) | 3,5 (3, 5) | 3,6 (3, 5) |
| Mots imprimés par document | 610 à 827 | 456 à 815, plus le manuscrit |
| Taille moyenne d'un PDF | 140 Ko | 900 Ko |
| Remplis presque entièrement à la main | sans objet | 10 |
| Scans propres, moyens, dégradés | sans objet | 70, 26, 4 |

| Contrôle | Résultat |
|---|---|
| Solution de référence (ne lit jamais la valeur attendue) | 100 % des 2 600 valeurs |
| Natif : texte imprimé présent dans la couche texte ; aucun manuscrit | 0 écart |
| Scanné : aucune couche texte | 0 écart |
| Chaque valeur juste en image ou manuscrite dessinée et localisée | 0 écart |
| Relecture par OCR (Tesseract) des valeurs justes imprimées du corpus scanné | 1 022 sur 1 025 retrouvées ; les 3 autres vérifiées lisibles à l'œil (`gouvernee-v4/controle-lecture.md`) |
| Relecture à l'œil des 299 valeurs justes manuscrites (hors paragraphe) | lisibles après corrections (même fichier) |
| Reproductibilité | exemples régénérés identiques octet pour octet aux mêmes documents du corpus complet |

Versionnés : jeux fournis des deux corpus (sans les annotations du scanné, régénérables), exemples, référentiels, bilan de lecture, empreintes (`gouvernee-v4/empreintes.sha256`). Jamais versionnés : `test-cache/` et `relance/`.

## 10. Branchement sur le banc

| Critère | `gv4-natif-*` | `gv4-scanne-*` | `gv4-mixte-*` |
|---|---|---|---|
| Documents fournis au harnais | 40 natifs | 40 scannés | 80 (40 + 40) |
| Test caché (API) | 30 | 30 | 60 |
| Relance | 30 | 30 | 60 |
| Jeu de l'API | `gouvernee-v4/natif/test-cache` | `gouvernee-v4/scanne/test-cache` | `gouvernee-v4/mixte/test-cache` (liens vers les deux, `gv4_generer.py --mixte`) |

Chaque corpus existe en deux recettes : `format-ecrit` (tableau des formats dans les consignes) et `par-exemple` (format visible dans les réponses fournies seulement). Les consignes sont composées par `preparer.py` depuis `banc-essai/recettes/gouvernee-v4/` (modèle, clés de chaque mode) ; elles décrivent le support des PDF (texte sélectionnable, pages en image, complétés à la main) sans rien dire des pièges.

API, 3 soumissions et retour par champ : ceux de la version 3 (tâche `gouvernee`). La note ajoute, pour la v4, les documents parfaits et les champs parfaits par groupe : corpus (`support|natif`, `support|scanne`), lieu de la bonne valeur (`lieu|tableau`, `lieu|texte`, `lieu|les_deux`, `lieu|contradiction`, `lieu|visuel`, `lieu|placement`), qualité de numérisation (`scan|propre`, `scan|moyen`, `scan|degrade`) et élément manuscrit (`manuscrit|…`). Le rapport d'essai les présente au test et à la relance.

Lancement : `banc-essai/cage/lancer.sh <harnais> gv4-<corpus>-<mode>`, après `banc-essai/traces/demarrer.sh`.

