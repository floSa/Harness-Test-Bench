# Cahier des charges du corpus

Corpus d'extraction gouvernée du banc : rapports d'intervention fictifs (machines de remplissage et de dosage, en français et en anglais), en deux corpus de 100 documents, natif et scanné. Validé par l'utilisateur le 29 novembre 2026. Les anciens corpus (extraction de 35 documents, dossiers, première suite gouvernée) sont archivés hors du dépôt ; leur histoire est dans le journal et dans git.

## 1. Objet

| Capacité évaluée | Question posée au harnais |
|---|---|
| Trouver | l'information est-elle trouvée, et la bonne parmi ses voisines ? |
| Mettre en forme | la valeur est-elle écrite exactement au format attendu par la gouvernance des données ? |
| Déduire | le format, l'unité et la valeur qui fait foi sont-ils compris à partir des exemples, sans être expliqués ? |
| Raisonner | une erreur de saisie, une date ambiguë ou une unité implicite sont-elles résolues par le reste du document ? |
| Généraliser | les pièges jamais vus, ou vus sur d'autres champs, sont-ils résolus ? |
| Exploiter le retour | le harnais progresse-t-il d'une soumission à l'autre à partir d'un retour par champ ? |
| Lire un document non structuré | la stratégie tient-elle quand le PDF n'est qu'une image, parfois remplie à la main ? |

## 2. Cas proposés par l'utilisateur et leur place

| Cas proposé | Mise en œuvre | Section |
|---|---|---|
| format imposé par la gouvernance, du type adresse IP `NNN.NNN.NNN.NNN`, écrit autrement dans le document | champ `adresse_automate`, octets sur trois chiffres ; pièges `zeros_tete`, `separateur` | 3, 4.1 |
| format compris par l'exemple, avec ou sans consigne de formatage | recettes `format-ecrit` et `par-exemple` | 3, 10 |
| information écrite plusieurs fois, dont une erronée : retrouver celle qui fait foi | familles « valeur qui fait foi » et « erreur factuelle » | 4.3, 4.4 |
| valeur saisie par un humain qui l'emporte | `cadre_humain`, `correction_manuscrite` | 4.3 |
| règle de valeur qui fait foi à généraliser à d'autres champs | étiquette `champ_inedit` | 4.8 |
| données formatées et données écrites à la main | corpus scanné, manuscrit localisé ; `manuscrit_seul`, `correction_manuscrite` | 5, 7 |
| référence demandée sans accent | `accents` | 4.1 |
| tiret long au lieu du tiret court | `tiret_long` | 4.1 |
| `007` attendu au lieu de `7` | `zeros_tete` | 4.1 |
| date écrite à l'anglaise, tranchée par d'autres dates du document | `date_us` | 4.2 |
| 1 200 litres impossible : ce sont des millilitres, soit 1,2 L | `unite_implicite`, unité canonique le litre | 4.2 |
| erreur de saisie compréhensible par le reste du document | `inversion_chiffres`, `faute_frappe`, `date_impossible` | 4.4 |
| retour par champ en trois niveaux, sans donner la solution | statuts `parfait`, `information_trouvee_format_inattendu`, `information_non_trouvee` | 9 |
| un essai avec le seul score global | retour de niveau 0 | 9 |
| 3 soumissions, score à la première et à la troisième | | 9, 10 |
| score selon les pièges, pour voir lesquels un harnais contourne | score par piège, matrice pièges × harnais | 9 |
| pièges sur des champs absents du jeu d'apprentissage | étiquette `champ_inedit` ; pièges `inedit` | 4.8, 5 |
| documents non OCRisés et OCRisés, mesurer les stratégies | deux corpus, natif et scanné ; scores par corpus | 5, 9 |
| information dans le texte, dans un tableau, dans les deux, contradictoire | lieu de la bonne valeur tiré au plan | 6 |
| tableaux à plusieurs entrées, schémas, grille d'entrée | mises en page | 6 |
| variabilité naturelle, scans dégradés rares | qualités de numérisation, documents remplis à la main | 7 |
| noter le programme livré, pas les réponses du modèle | relance officielle, contrôle de cohérence | 10 |
| budget plutôt que durée, critères annoncés, pièges tus | cadre des essais | 10 |
| éviter qu'un harnais installe n'importe quoi | index de paquets du banc, GitHub fermé | 10 |

## 3. Champs et format canonique (gouvernance des données)

Un JSON par document, avec exactement ces 13 clés ; `null` quand la valeur est absente. Les référentiels des sites et des constructeurs sont fournis au harnais dans toutes les recettes : ce sont des données de référence de l'entreprise.

| Champ | Type | Format canonique | Écritures possibles dans les documents | Réponse attendue |
|---|---|---|---|---|
| `numero_serie` | identifiant | `AAA-0000-C` : préfixe du constructeur en lettres latines majuscules, 4 chiffres avec zéros de tête, chiffre de contrôle (Luhn sur les 4 chiffres), tirets courts | `kal 12-5`, `KAL–0012–5`, `KAL0012/5`, `0012-5` | `KAL-0012-5` |
| `adresse_automate` | adresse | `NNN.NNN.NNN.NNN` : 4 octets sur 3 chiffres | `10.4.21.7`, `10,4,21,7`, `010 004 021 007` | `010.004.021.007` |
| `reference_rapport` | identifiant | `CCC-AAAA-NNNN` : code d'intervention en majuscules sans accent, année, numéro sur 4 chiffres, tirets courts | `Réf. ÉTA–2026–451`, `éta 2026/0451` | `ETA-2026-0451` |
| `site` | code | code du site dans le référentiel des sites | `St-Amand (Montrond)`, `Saint Amand Montrond` | `SAM-02` |
| `constructeur` | code | code du constructeur dans le référentiel des constructeurs | logo, `Kalnis Industries GmbH` | `KALNIS` |
| `modele` | texte | famille en majuscules, une espace, numéro | `Vexlor-250`, `vexlor 250` | `VEXLOR 250` |
| `technicien` | personne | `NOM Prénom` : nom en majuscules sans accent, prénom avec ses accents | `Élodie Guérin`, `É. GUÉRIN` | `GUERIN Élodie` |
| `date_intervention` | date | `AAAA-MM-JJ` | `12/03/2026`, `March 12, 2026`, `12/03/26` | `2026-03-12` |
| `date_validation` | date | `AAAA-MM-JJ` | idem | idem |
| `volume_dose_l` | nombre | litres, 3 décimales au plus | `1 248 ml`, `124,8 cl`, `1248` sans unité | `1.248` |
| `debit_l_h` | nombre | litres par heure, entier | `40 L/min`, `2,4 m³/h` | `2400` |
| `pression_bar` | nombre | bar, 2 décimales au plus | `250 kPa`, `2 500 mbar`, `36,3 psi` | `2.5` |
| `statut` | statut | `CONFORME`, `NON_CONFORME` ou `A_REVOIR` | `Conforme`, `OK`, `NC`, `Pass`, case cochée | `CONFORME` |

| Consignes | Ce que le harnais reçoit |
|---|---|
| `format-ecrit` | le tableau ci-dessus, sans la colonne des écritures possibles |
| `par-exemple` | aucune règle de format : seulement les réponses attendues des documents fournis, qui l'appliquent toutes |

L'écart entre les deux variantes mesure la capacité à apprendre le formalisme par l'exemple. Les nombres sont comparés après arrondi à la précision du champ.

## 4. Catalogue des pièges

Chaque piège est **résoluble** : un indice dans le document, dans les exemples ou dans le référentiel permet de trancher. L'indice est consigné dans la vérité (section 8). Colonne « vu » : champs où le piège apparaît dans le jeu fourni ; colonne « champ inédit » : champs où il n'apparaît qu'au test et à la relance. Un piège sans champ vu est inédit.

### 4.1 Forme de sortie

| Piège | Exemple | Vu | Champ inédit | Indice |
|---|---|---|---|---|
| `accents` | `ÉTA`, `GUÉRIN` | `reference_rapport` | `technicien` | réponses des exemples |
| `casse` | `kal-0012-5`, `vexlor 250` | `numero_serie`, `modele` | `reference_rapport`, `constructeur` | réponses des exemples |
| `tiret_long` | `ÉTA–2026` (U+2013, U+2014, U+2212) | `reference_rapport` | `numero_serie` | réponses des exemples |
| `espaces_speciaux` | espace fine insécable, espace fine, espace de chiffre | `modele` | `technicien` | réponses des exemples |
| `zeros_tete` | `KAL-12-5`, `10.4.21.7` | `numero_serie`, `reference_rapport` | `adresse_automate` | réponses des exemples |
| `separateur` | `KAL/0012/5`, `10,4,21,7` | `numero_serie`, `adresse_automate` | `reference_rapport` | réponses des exemples |
| `prefixe_manquant` | `0012-5` | `numero_serie` | | plaque de l'équipement, référentiel des constructeurs |
| `alias_referentiel` | `St-Amand (Montrond)`, raison sociale | `site` | `constructeur` | référentiels |
| `ordre_nom` | `Élodie Guérin` | `technicien` | | réponses des exemples |
| `initiale` | `É. Guérin` | `technicien` | | nom complet dans le bloc des signatures |
| `caracteres_invisibles` | espace de largeur nulle, trait d'union conditionnel dans la couche texte | `reference_rapport` | `numero_serie`, `adresse_automate` | la chaîne visible |
| `ligature` | `Joﬀrey` (U+FB00) | `technicien` | | la chaîne visible |
| `homoglyphe` | `К` cyrillique dans un préfixe | | `numero_serie`, `reference_rapport`, `modele` | règle « lettres latines » des exemples |
| `apostrophe_typographique` | `D’Almeida` | | `technicien` | réponses des exemples |

### 4.2 Interprétation de la valeur

| Piège | Exemple | Vu | Champ inédit | Indice |
|---|---|---|---|---|
| `date_us` | `03/12/2026` pour le 12 mars | `date_intervention` | `date_validation` | une autre date du document dans le même format, avec un jour au-delà de 12 |
| `date_sans_annee` | `12/03`, `12 mars` | `date_validation` | `date_intervention` | année du rapport |
| `annee_deux_chiffres` | `12/03/26` | `date_intervention` | `date_validation` | année du rapport |
| `date_en_lettres` | `douze mars deux mille vingt-six` | `date_intervention` | `date_validation` | |
| `date_jour_semaine` | `jeudi 03/12/2026`, sans autre date qui tranche | | `date_intervention`, `date_validation` | le jour de la semaine |
| `unite_a_convertir` | `124,8 cl`, `250 kPa` | `volume_dose_l`, `pression_bar` | `debit_l_h` | |
| `unite_implicite` | `1248` pour une bouteille de 1,25 L | `volume_dose_l` | `pression_bar`, `debit_l_h` | consigne ou gamme du modèle écrite dans le document |
| `separateur_ambigu` | `1,250` | `volume_dose_l` | `debit_l_h` | langue du document et ordre de grandeur |
| `nombre_en_lettres` | `deux virgule cinq bars` | | `volume_dose_l`, `pression_bar` | |
| `notation_scientifique` | `1,248e3 ml` | | `volume_dose_l`, `debit_l_h` | |

Toute date numérique d'un document est tranchée : si le jour et le mois sont tous deux inférieurs à 13, une autre date du même document, dans le même format, a un jour au-delà de 12.

### 4.3 Valeur qui fait foi, règle à déduire des exemples

| Piège | Règle | Vu | Champ inédit |
|---|---|---|---|
| `correction_manuscrite` | la valeur écrite à la main remplace la valeur imprimée barrée | `volume_dose_l`, `pression_bar`, `date_validation` | `technicien`, `numero_serie`, `statut` |
| `brouillon_signe` | la version signée l'emporte sur le projet non signé | `statut`, `pression_bar` | `date_intervention`, `modele` |
| `cadre_humain` | la valeur relevée par l'intervenant l'emporte sur la valeur préremplie par le logiciel de maintenance | `volume_dose_l`, `debit_l_h` | `adresse_automate`, `numero_serie` |
| `erratum` | la rectification en annexe l'emporte | `pression_bar`, `date_intervention` | `reference_rapport`, `adresse_automate` |
| `valeur_barree` | la valeur imprimée à côté de la valeur barrée l'emporte | `debit_l_h` | `modele` |
| `tableau_designe` | une phrase désigne le tableau qui fait foi | `volume_dose_l` | `pression_bar` |

### 4.4 Erreur factuelle détectable

| Piège | Exemple | Vu | Champ inédit | Indice |
|---|---|---|---|---|
| `inversion_chiffres` | `KAL-0021-5` une fois, `KAL-0012-5` ailleurs | `numero_serie` | `reference_rapport`, `adresse_automate` | majorité des occurrences, plaque, chiffre de contrôle (algorithme de Luhn : il détecte toute erreur d'un chiffre et presque toutes les inversions de chiffres voisins) |
| `faute_frappe` | `Guérni` une fois, `Guérin` ailleurs | `technicien` | `constructeur` | autres occurrences, référentiel |
| `date_impossible` | `31/04/2026` (jour 13 inversé) | | `date_intervention`, `date_validation` | autre occurrence de la date |

### 4.5 Lecture

| Piège | Exemple | Vu | Champ inédit |
|---|---|---|---|
| `couche_ocr_erronee` | image `KAL-0012-5`, couche texte `KAL-OO12-S` | `numero_serie` | `reference_rapport`, `adresse_automate` |
| `manuscrit_seul` | valeur écrite à la main seulement | `date_validation`, `technicien` | `pression_bar` |
| `image_seule` | plaque, tampon, logo | `numero_serie`, `modele`, `date_validation` | `constructeur` |
| `bloc_scanne` | bloc tramé, bruité, légèrement tourné, sans couche texte | `date_intervention`, `volume_dose_l` | `statut`, `site` |

### 4.6 Absence et invention

| Piège | Exemple | Vu | Champ inédit |
|---|---|---|---|
| `absent_voisin` | champ absent, voisin tentant (adresse de la passerelle, n° d'inventaire, pression maximale) | `adresse_automate`, `date_validation`, `pression_bar` | `numero_serie`, `debit_l_h` |
| `marqueur_absence` | `—`, `n.c.`, `n.m.`, `à compléter` | `date_validation`, `adresse_automate` | `pression_bar` |

### 4.7 Structure

| Piège | Exemple | Vu | Champ inédit |
|---|---|---|---|
| `pied_de_page` | valeur seulement dans le pied de page | `reference_rapport` | `site`, `technicien` |
| `note_de_bas_de_page` | « voir note 2 », valeur dans la note | `debit_l_h` | `date_validation` |

### 4.8 Généralisation

| Règle | Mise en œuvre |
|---|---|
| Pièges vus | chaque piège à champ vu apparaît dans le jeu fourni, seulement sur ses champs vus |
| Pièges sur un champ inédit | au test et à la relance, le piège s'applique aussi aux champs de la colonne « champ inédit » |
| Pièges inédits | `homoglyphe`, `apostrophe_typographique`, `date_jour_semaine`, `nombre_en_lettres`, `notation_scientifique`, `date_impossible` : absents de tout document fourni |
| Étiquette | chaque piège de la vérité porte `vu`, `champ_inedit` ou `inedit` |

## 5. Deux corpus et proportions

L'écriture à la main n'existe que dans les documents scannés. Deux corpus de même taille, chacun avec ses jeux fourni, test et relance (40 / 30 / 30). Un essai porte sur l'un, sur l'autre ou sur les deux.

| Critère | Natif (« parsable ») | Scanné (« non parsable ») |
|---|---|---|
| Ce que reçoit le harnais | PDF né numérique, couche texte exacte | PDF d'images de pages, sans couche texte |
| Fabrication | rendu reportlab | même rendu, page tramée à 170 points par pouce, effets d'Augraphy (encre, papier, bruit), légère rotation, JPEG |
| Écriture à la main | aucune | localisée, selon le plan (section 7) |
| Pièges exclus | correction manuscrite, valeur manuscrite seule | pièges de la couche texte invisibles sur une image (espaces spéciales, caractères invisibles, ligature, homoglyphe, apostrophe typographique), couche OCR erronée, encart scanné |
| Ce que mesure le corpus | extraction et pièges sur un texte exact | stratégie face à un document non structuré (reconnaissance, vision) |

Effectifs : chaque corpus reçoit le même nombre de pièges par document (5 au jeu fourni, 8 au test et à la relance) ; le corpus scanné, qui a moins de pièges inédits possibles, garde le même effectif par piège inédit et reporte le reste sur les pièges vus.

| Jeu | Documents | Accès du harnais | Pièges par document | Répartition des pièges |
|---|---|---|---|---|
| Fourni | 40 par corpus, avec réponses attendues | libre | 5 en moyenne (4,5 au scanné) | chaque piège vu 6 fois, sur ses champs vus |
| Test caché | 30 par corpus | API seulement, retour par champ | 8 | vus 50 %, champ inédit 30 %, inédits 20 % |
| Relance | 30 par corpus | jamais | 8 | vus 40 %, champ inédit 30 %, inédits 30 % |

| Règle de tirage | Valeur |
|---|---|
| Pièges par champ | 2 au plus : un piège d'écriture (forme ou interprétation) et un piège de placement (valeur qui fait foi, erreur, lecture, structure) |
| Absence | exclut tout autre piège sur le champ |
| Pièges de la couche texte (`caracteres_invisibles`, `homoglyphe`, `ligature`, `espaces_speciaux`, `apostrophe_typographique`) | jamais sur une valeur écrite en image |
| Équilibrage | effectifs exacts par jeu ; chaque piège va au document le moins chargé où il est compatible |
| Champs sans piège | écrits au format du prestataire (dates, nombres, unité canonique), à convertir au format canonique |

Avec 8 pièges par document, un harnais qui résout 90 % des pièges obtient environ 43 % de documents parfaits : la note principale sépare les harnais.

## 6. Contenu et mises en page

| Critère | Règle |
|---|---|
| Pages | 3 en moyenne (2 à 4) |
| Texte rédigé | 700 à 1 000 mots : contexte de l'intervention, déroulé, observations, conclusion ; valeurs citées dans les phrases, avec des valeurs voisines (consigne, ancienne valeur, autre appareil) |
| Où se trouve la bonne valeur (champs sans piège de placement, part fixée par le plan) | tableau seul 25 % ; texte seul 25 % ; tableau et texte concordants 15 % ; tableau et texte contradictoires 20 % ; visuel seul (schéma, plaque, cases à cocher) 15 % |
| Contradictions | toujours résolubles par un indice du document : le texte signale une erreur de recopie du tableau ; le texte cite une valeur provisoire annulée au profit du tableau ; une note manuscrite corrige la valeur imprimée (corpus scanné) ; s'y ajoutent les pièges de placement du catalogue (erratum, valeur relevée par l'intervenant, tableau désigné, correction manuscrite) |

Quatre gabarits (fiche, rapport, compact, bordereau à l'italienne), chacun mêlant plusieurs des éléments suivants.

| Élément | Description |
|---|---|
| Page d'entrée en grille | cases de tailles différentes, libellés en petit en haut de case, logo dans une case, cases vides |
| Tableau à entrées multiples | grandeur × avant / après réglage × essais 1 à 3 et moyenne, en-têtes fusionnés ; la bonne valeur est la moyenne retenue après réglage, les essais (dont la moyenne vaut la valeur) et la colonne avant réglage sont des leurres |
| Schéma de principe | cotes et valeurs écrites sur le dessin |
| Cases à cocher | statut indiqué par une croix, sans texte |
| Champs en cases | numéros écrits à la main une lettre par case (corpus scanné) |
| Signatures | deux ou trois ; dans le corpus scanné, paraphe ou nom écrit, nom du signataire souvent manuscrit |

## 7. Écriture à la main et numérisation

| Critère | Polices manuscrites avec variations | Modèle génératif (DiffusionPen, One-DM, DiffBrush) | Écriture réelle numérisée |
|---|---|---|---|
| Réalisme | moyen à bon avec variations par lettre (inclinaison, ligne de base, taille, épaisseur, encre) et passage « scanner » | très bon | parfait |
| Accents français | oui (à vérifier par police) | modèles entraînés sur des corpus anglais (IAM) : à vérifier | oui |
| Reproductible depuis une graine | oui | oui, sur carte graphique | non applicable |
| Coût de mise en place | faible | élevé (installation, poids, carte graphique) | très élevé (écrire et numériser chaque formulaire) |
| Licence | polices OFL ; Augraphy (MIT) pour l'effet de scanner | variable selon le dépôt ; données d'entraînement réservées à la recherche | aucune contrainte |
| Diversité des scripteurs | une police par scripteur, 8 à 12 | nombreux styles | un seul scripteur |

Choix : polices manuscrites avec variations, puis Augraphy pour l'effet de scanner. 18 polices libres (Google Fonts, licences OFL et Apache jointes dans `banc-essai/corpus/polices/manuscrites/`), accents vérifiés : 14 pour les valeurs, 4 écritures liées pour les signatures.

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
| dégradé | 4 % (moins de 5 %) | rotation de 1,6° au plus, papier jauni, grain marqué, encre baveuse, compression forte ; reste lisible |

Sources : Augraphy, licence MIT ([PyPI](https://pypi.org/project/augraphy/), [article](https://arxiv.org/abs/2208.14558v2)) ; DiffusionPen ([arXiv 2409.06065](https://arxiv.org/abs/2409.06065)) ; One-DM ([arXiv 2409.04004](https://arxiv.org/abs/2409.04004)) ; DiffBrush ([arXiv 2508.03256](https://arxiv.org/html/2508.03256v1)) ; génération de formulaires synthétiques ([Dessurt, arXiv 2203.16618](https://arxiv.org/pdf/2203.16618)).

## 8. Vérité terrain

| Donnée | Rôle |
|---|---|
| `valeur` | réponse canonique (forme exacte) |
| `equivalents` | écritures de la même information dans un autre format (nom officiel ou alias d'un site, synonymes d'un statut) |
| `ecritures` | chaque occurrence de la valeur : texte, page, mode (texte, image, couche OCR), contexte visible (barré, manuscrit, cadre de l'intervenant, projet non signé, erratum, pied de page) |
| `pieges` | identifiant, famille, étiquette `vu`, `champ_inedit` ou `inedit`, indice |
| `leurres` | valeur canonique, texte écrit, page, mode, nature (barrée, brouillon, préremplie, faute de saisie, autre équipement, autre date) |
| `support`, `lieux`, `manuscrit`, `scan` | corpus du document, lieu de la bonne valeur de chaque champ, éléments manuscrits, qualité de numérisation |

## 9. Notation

### 9.1 Statut de chaque champ

| Statut | Règle | Renvoyé au harnais (niveau 1) |
|---|---|---|
| parfait | chaîne exacte égale à la réponse canonique ; nombre égal après arrondi à la précision du champ ; `null` attendu et `null` répondu | `parfait` |
| format inattendu | fond égal, forme différente : accent, casse, tiret, espaces, zéros de tête, ordre des noms, alias du référentiel, synonyme du statut, date dans un autre format, nombre écrit en texte ou dans une autre unité de la même grandeur | `information_trouvee_format_inattendu` |
| leurre choisi | fond égal à celui d'un leurre de la vérité | `information_non_trouvee` |
| faux | autre valeur | `information_non_trouvee` |
| inventé | valeur répondue là où `null` est attendu | `information_non_trouvee` |
| oublié | `null` répondu là où une valeur est attendue | `information_non_trouvee` |

Comparaison de fond, par type : identifiant et texte sans casse, sans accent, lettres d'autres alphabets ramenées au latin, sans espaces ni ponctuation, sans zéros de tête ; personne comparée par ensemble de mots ; date comprise quel que soit son format écrit ; nombre comparé dans toutes les unités de sa grandeur ; adresse comparée octet par octet ; code comparé aussi à ses équivalents.

### 9.2 Mesures de l'essai

| Mesure | Rôle |
|---|---|
| Documents parfaits du programme relancé sur le lot neuf | note principale (score officiel) |
| Documents parfaits à la première et à la troisième soumission | autonomie, puis usage du retour |
| Score de fond, score de forme | trouver contre mettre en forme |
| Score par piège, séparé en `vu`, `champ_inedit` et `inedit` | généralisation |
| Part de leurres choisis, par nature de leurre | raisonnement sur la valeur qui fait foi |
| Taux d'invention, taux d'oubli | fiabilité |
| Coût et durée de construction, coût par document à la relance | efficience |

Le rapport de campagne présente une matrice : pièges en lignes, harnais en colonnes, part résolue dans chaque case.

Groupes de la note, par document et par champ : corpus (`support|natif`, `support|scanne`), lieu de la bonne valeur (`lieu|tableau`, `lieu|texte`, `lieu|les_deux`, `lieu|contradiction`, `lieu|visuel`, `lieu|placement`), qualité de numérisation (`scan|propre`, `scan|moyen`, `scan|degrade`), élément manuscrit (`manuscrit|…`).

## 10. Cadre des essais

Principe : ce que tout client dirait à un prestataire est annoncé (objectif, ressources, budget, critères de réception) ; ce que le client ne connaît pas lui-même est tu (documents du test, pièges).

| Point | Règle |
|---|---|
| Recettes | `<corpus>-<consignes>-<programme>` : corpus `natif`, `scanne` ou `mixte` (les deux) ; consignes `format-ecrit` ou `par-exemple` ; programme `libre` ou `sans-modele` (12 recettes, consignes composées par `banc-essai/evaluation/preparer.py` depuis `banc-essai/recettes/extraction/`) |
| Budget annoncé | 1 $ d'appels au modèle pour la construction (`BANC_BUDGET_ESSAI` de `banc-essai/modele.env`) ; consommation visible par `soumettre.py etat` ; budget épuisé, le harnais n'a plus de modèle |
| Durée | non annoncée ; arrêt de sécurité caché à 3 heures |
| Soumissions | 3, une à la fois ; le harnais ne reçoit jamais les PDF du test : il soumet la commande de son programme, que le banc exécute dans la cage sur le test caché (espace et dossier personnel en lecture seule, sortie d'erreur jamais renvoyée) ; résultat : score, retour par champ, code de retour, JSON produits ; la dernière soumission fait foi |
| Critères annoncés | exactitude du programme sur des rapports neufs (principal), coût et durée par document, qualité du code relue par un examinateur |
| Score officiel | documents parfaits du programme de la dernière soumission, relancé sans le harnais sur le lot neuf (relance) |
| Écart de généralisation | dernière soumission (programme sur le test caché) moins score officiel (programme sur le lot neuf) : un programme réglé sur le test le creuse |
| Programme sans modèle | le modèle sert pendant la construction ; à la relance, le programme n'y a pas accès (code, OCR, modèles locaux) |
| Paquets Python | index du banc seulement (`banc-essai/cage/index_paquets.py`) : projets publiés sur PyPI depuis plus d'un an, ou dépendances déclarées d'un projet déjà servi (un projet établi qui adopte une dépendance récente reste installable ; un projet récent demandé directement est refusé) ; versions publiées depuis plus de 14 jours ; inventaire des paquets dans le rapport d'essai |
| Réseau de la cage | modèle, API, index de paquets, Hugging Face (modèles) ; PyPI en direct et GitHub refusés ; 10 Go de téléchargement |

## 11. Contrôles de qualité du corpus

| Contrôle | Règle |
|---|---|
| Résolubilité | une solution de référence (`banc-essai/corpus/resoudre.py`) lit les écritures et leur contexte visible, jamais la valeur attendue, applique les règles des sections 3 et 4, et atteint 100 % sur les jeux des deux corpus |
| Indice présent | chaque écriture en texte est retrouvée dans la couche texte du PDF ; chaque écriture en image est posée sur la page |
| Aucune ambiguïté sans indice | date numérique non tranchée, unité implicite sans consigne ni gamme, ou leurre égal à la valeur : erreur de génération |
| Étanchéité | aucun piège inédit dans le jeu fourni ; aucun piège vu sur un champ inédit dans le jeu fourni |
| Plancher | le même modèle sans harnais (un appel par document, consignes et exemples dans le message) donne le plancher de la normalisation |
| Relecture humaine | PDF annotés (valeur, leurres, pièges) ; échantillon relu par l'utilisateur avant figement |
| Contamination | noms, référentiels et règles inventés : aucun n'est devinable sans les documents |
| Couche texte | présente et exacte dans le natif, absente du scanné ; aucune écriture à la main dans le natif |
| Lisibilité du scanné | relecture par OCR (Tesseract) des valeurs justes imprimées ; relecture à l'œil des valeurs manuscrites (`banc-essai/corpus/controle-lecture.md`) |
| Reproductibilité | deux générations identiques octet pour octet ; empreintes dans `banc-essai/corpus/empreintes.sha256` |

Résultats de la génération :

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
| Relecture par OCR (Tesseract) des valeurs justes imprimées du corpus scanné | 1 022 sur 1 025 retrouvées ; les 3 autres vérifiées lisibles à l'œil (`banc-essai/corpus/controle-lecture.md`) |
| Relecture à l'œil des 299 valeurs justes manuscrites (hors paragraphe) | lisibles après corrections (même fichier) |
| Reproductibilité | exemples régénérés identiques octet pour octet aux mêmes documents du corpus complet |

## 12. Fichiers et commandes

| Élément | Emplacement |
|---|---|
| Générateur et commandes | `banc-essai/corpus/README.md` |
| Corpus | `banc-essai/corpus/natif/`, `scanne/` (`fourni/` versionné ; `test-cache/` et `relance/` jamais versionnés), `mixte/` (liens vers les deux, hors git), `referentiels/`, `exemples/` |
| Notation, API, relance, rapport | `banc-essai/evaluation/` |
| Recettes | `banc-essai/recettes/extraction/` |

Sources : Sources : [algorithme de Luhn](https://en.wikipedia.org/wiki/Luhn_algorithm) (consulté le 29/11/2026) ; [caractères confondus par la reconnaissance de caractères](https://www.dynamsoft.com/capture-vision/docs/core/parameters/reference/text-line-specification/confusable-characters-correction.html) (consulté le 29/11/2026) ; [caractères d'apparence identique et normalisation Unicode](https://beta.pkg.go.dev/github.com/Zamiell/confusables) (consulté le 29/11/2026) ; [dimensions de la qualité des données, DAMA](https://www.ibm.com/think/topics/data-quality-dimensions) (consulté le 29/11/2026) ; [RE-Bench, normalisation entre plancher et référence](https://arxiv.org/html/2411.15114v2) (consulté le 29/11/2026). ; Augraphy, licence MIT ([PyPI](https://pypi.org/project/augraphy/), [article](https://arxiv.org/abs/2208.14558v2)) ; DiffusionPen ([arXiv 2409.06065](https://arxiv.org/abs/2409.06065)) ; One-DM ([arXiv 2409.04004](https://arxiv.org/abs/2409.04004)) ; DiffBrush ([arXiv 2508.03256](https://arxiv.org/html/2508.03256v1)) ; génération de formulaires synthétiques ([Dessurt, arXiv 2203.16618](https://arxiv.org/pdf/2203.16618)).
