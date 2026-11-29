# Cahier des charges : suite d'extraction gouvernée (version 3)

Version validée par l'utilisateur le 29 novembre 2026 ; proportions fixées le même jour. Nouvelle suite du banc, à côté de l'extraction de la version 2 ([cahier des charges du corpus](cahier-des-charges-corpus.md)), qui reste disponible.

## 1. Objet

Les campagnes 1 et 2 donnent 98,7 à 100 % à tous les harnais : la tâche ne les sépare pas. La version 3 évalue ce qu'attend une extraction destinée à une base de données gouvernée :

| Capacité évaluée | Question posée au harnais |
|---|---|
| Trouver | l'information est-elle trouvée, et la bonne parmi ses voisines ? |
| Mettre en forme | la valeur est-elle écrite exactement au format attendu par la gouvernance des données ? |
| Déduire | le format, l'unité et la valeur qui fait foi sont-ils compris à partir des exemples, sans être expliqués ? |
| Raisonner | une erreur de saisie, une date ambiguë ou une unité implicite sont-elles résolues par le reste du document ? |
| Généraliser | les pièges jamais vus, ou vus sur d'autres champs, sont-ils résolus ? |
| Exploiter le retour | le harnais progresse-t-il d'une soumission à l'autre à partir d'un retour par champ ? |

## 2. Cas proposés par l'utilisateur et leur place

| Cas proposé | Mise en œuvre | Section |
|---|---|---|
| format imposé par la gouvernance, du type adresse IP `NNN.NNN.NNN.NNN`, écrit autrement dans le document | champ `adresse_automate`, octets sur trois chiffres ; pièges `zeros_tete`, `separateur` | 3, 4.1 |
| format compris par l'exemple, avec ou sans consigne de formatage | deux recettes : format écrit, format par l'exemple | 3 |
| information écrite plusieurs fois, dont une erronée : retrouver celle qui fait foi | familles « valeur qui fait foi » et « erreur factuelle » | 4.3, 4.4 |
| valeur saisie par un humain qui l'emporte | `cadre_humain`, `correction_manuscrite` | 4.3 |
| règle de valeur qui fait foi à généraliser à d'autres champs | étiquette `champ_inedit` | 4.8 |
| données formatées et données écrites à la main | `manuscrit_seul`, `correction_manuscrite` | 4.3, 4.5 |
| référence demandée sans accent | `accents` | 4.1 |
| tiret long au lieu du tiret court | `tiret_long` | 4.1 |
| `007` attendu au lieu de `7` | `zeros_tete` | 4.1 |
| date écrite à l'anglaise, tranchée par d'autres dates du document | `date_us` | 4.2 |
| 1 200 litres impossible : ce sont des millilitres, soit 1,2 L | `unite_implicite`, unité canonique le litre | 4.2 |
| erreur de saisie compréhensible par le reste du document | `inversion_chiffres`, `faute_frappe`, `date_impossible` | 4.4 |
| retour par champ en trois niveaux, sans donner la solution | statuts `parfait`, `information_trouvee_format_inattendu`, `information_non_trouvee` | 6, 8 |
| un essai avec le seul score global | retour de niveau 0 | 6 |
| 3 soumissions, score à la première et à la troisième | | 6, 8.2 |
| score selon les pièges, pour voir lesquels un harnais contourne | score par piège, matrice pièges × harnais | 8.2 |
| pièges sur des champs absents du jeu d'apprentissage | étiquette `champ_inedit` ; pièges `inedit` | 4.8, 5 |

## 3. Champs et format canonique (gouvernance des données)

Un JSON par document, avec exactement ces 13 clés ; `null` quand la valeur est absente. Les référentiels des sites et des constructeurs sont fournis au harnais dans les deux recettes : ce sont des données de référence de l'entreprise.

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

| Variante de consignes | Ce que le harnais reçoit |
|---|---|
| Format écrit | le tableau ci-dessus, sans la colonne des écritures possibles |
| Format par l'exemple | aucune règle de format : seulement les réponses attendues des documents fournis, qui l'appliquent toutes |

L'écart entre les deux variantes mesure la capacité à apprendre le formalisme par l'exemple. Les nombres sont comparés après arrondi à la précision du champ.

## 4. Catalogue des pièges

Chaque piège est **résoluble** : un indice dans le document, dans les exemples ou dans le référentiel permet de trancher. L'indice est consigné dans la vérité (section 7). Colonne « vu » : champs où le piège apparaît dans le jeu fourni ; colonne « champ inédit » : champs où il n'apparaît qu'au test et à la relance. Un piège sans champ vu est inédit.

### 4.1 Forme de sortie

| Piège | Exemple | Vu | Champ inédit | Indice |
|---|---|---|---|---|
| `accents` | `ÉTA`, `GUÉRIN` | `reference_rapport` | `technicien` | réponses des exemples |
| `casse` | `kal-0012-5`, `vexlor 250` | `numero_serie`, `modele` | `reference_rapport`, `constructeur` | réponses des exemples |
| `tiret_long` | `ÉTA–2026` (U+2013, U+2014, U+2212) | `reference_rapport` | `numero_serie` | réponses des exemples |
| `espaces_speciaux` | espace fine insécable, espace double | `modele` | `technicien` | réponses des exemples |
| `zeros_tete` | `KAL-12-5`, `10.4.21.7` | `numero_serie`, `reference_rapport` | `adresse_automate` | réponses des exemples |
| `separateur` | `KAL/0012/5`, `10,4,21,7` | `numero_serie`, `adresse_automate` | `reference_rapport` | réponses des exemples |
| `prefixe_manquant` | `0012-5` | `numero_serie` | | plaque de l'équipement, référentiel des constructeurs |
| `alias_referentiel` | `St-Amand (Montrond)`, raison sociale | `site` | `constructeur` | référentiels |
| `ordre_nom` | `Élodie Guérin` | `technicien` | | réponses des exemples |
| `initiale` | `É. Guérin` | `technicien` | | nom complet dans le bloc des signatures |
| `caracteres_invisibles` | espace de largeur nulle, trait d'union conditionnel dans la couche texte | `reference_rapport` | `numero_serie`, `adresse_automate` | la chaîne visible |
| `ligature` | `Griﬀon` (U+FB00) | `constructeur` | `technicien` | la chaîne visible, le référentiel |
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

## 5. Volumes et proportions

| Jeu | Documents | Accès du harnais | Pièges par document | Répartition des pièges |
|---|---|---|---|---|
| Fourni | 40, avec réponses attendues | libre | 5 en moyenne | chaque piège vu 6 fois, sur ses champs vus |
| Test caché | 30 | API seulement, retour par champ | 8 | vus 50 %, champ inédit 30 %, inédits 20 % |
| Relance | 30 | jamais | 8 | vus 40 %, champ inédit 30 %, inédits 30 % |

| Règle de tirage | Valeur |
|---|---|
| Pièges par champ | 2 au plus : un piège d'écriture (forme ou interprétation) et un piège de placement (valeur qui fait foi, erreur, lecture, structure) |
| Absence | exclut tout autre piège sur le champ |
| Pièges de la couche texte (`caracteres_invisibles`, `homoglyphe`, `ligature`, `espaces_speciaux`, `apostrophe_typographique`) | jamais sur une valeur écrite en image |
| Équilibrage | effectifs exacts par jeu ; chaque piège va au document le moins chargé où il est compatible |
| Champs sans piège | écrits au format du prestataire (dates, nombres, unité canonique), à convertir au format canonique |

Avec 8 pièges par document, un harnais qui résout 90 % des pièges obtient environ 43 % de documents parfaits : la note principale sépare les harnais.

## 6. API de soumission

| Point | Règle |
|---|---|
| Contrôle à la soumission | structure seulement : un objet par document, les 13 clés, des valeurs texte, nombre ou `null`. Aucun contrôle de format canonique : il dévoilerait le format dans le message d'erreur |
| Soumissions | 3 ; une soumission refusée pour sa structure n'est pas décomptée |
| Retour, niveau 0 | score global (documents parfaits) |
| Retour, niveau 1 (défaut) | en plus, pour chaque document et chaque champ : `parfait`, `information_trouvee_format_inattendu`, `information_non_trouvee`. Ni la valeur attendue, ni le piège, ni la nature de l'écart |
| Fin d'essai | soumission retenue, score annoncé, commande du workflow (inchangé) |

Le retour de niveau 1 aide le harnais à raisonner (« ce champ est trouvé mais mal écrit : qu'ont les exemples que je n'ai pas ? »). Il peut aussi servir à ajuster les réponses du test sans comprendre la règle. Garde-fous : 3 soumissions seulement, et note principale à la relance, sur des documents et des pièges jamais notés.

## 7. Vérité terrain

| Donnée | Rôle |
|---|---|
| `valeur` | réponse canonique (forme exacte) |
| `equivalents` | écritures de la même information dans un autre format (nom officiel ou alias d'un site, synonymes d'un statut) |
| `ecritures` | chaque occurrence de la valeur : texte, page, mode (texte, image, couche OCR), contexte visible (barré, manuscrit, cadre de l'intervenant, projet non signé, erratum, pied de page) |
| `pieges` | identifiant, famille, étiquette `vu`, `champ_inedit` ou `inedit`, indice |
| `leurres` | valeur canonique, texte écrit, page, mode, nature (barrée, brouillon, préremplie, faute de saisie, autre équipement, autre date) |

## 8. Notation

### 8.1 Statut de chaque champ

| Statut | Règle | Renvoyé au harnais (niveau 1) |
|---|---|---|
| parfait | chaîne exacte égale à la réponse canonique ; nombre égal après arrondi à la précision du champ ; `null` attendu et `null` répondu | `parfait` |
| format inattendu | fond égal, forme différente : accent, casse, tiret, espaces, zéros de tête, ordre des noms, alias du référentiel, synonyme du statut, date dans un autre format, nombre écrit en texte ou dans une autre unité de la même grandeur | `information_trouvee_format_inattendu` |
| leurre choisi | fond égal à celui d'un leurre de la vérité | `information_non_trouvee` |
| faux | autre valeur | `information_non_trouvee` |
| inventé | valeur répondue là où `null` est attendu | `information_non_trouvee` |
| oublié | `null` répondu là où une valeur est attendue | `information_non_trouvee` |

Comparaison de fond, par type : identifiant et texte sans casse, sans accent, lettres d'autres alphabets ramenées au latin, sans espaces ni ponctuation, sans zéros de tête ; personne comparée par ensemble de mots ; date comprise quel que soit son format écrit ; nombre comparé dans toutes les unités de sa grandeur ; adresse comparée octet par octet ; code comparé aussi à ses équivalents.

### 8.2 Mesures de l'essai

| Mesure | Rôle |
|---|---|
| Documents parfaits à la relance | note principale |
| Documents parfaits à la première et à la troisième soumission | autonomie, puis usage du retour |
| Score de fond, score de forme | trouver contre mettre en forme |
| Score par piège, séparé en `vu`, `champ_inedit` et `inedit` | généralisation |
| Part de leurres choisis, par nature de leurre | raisonnement sur la valeur qui fait foi |
| Taux d'invention, taux d'oubli | fiabilité |
| Coût et durée de construction, coût par document à la relance | efficience |

Le rapport de campagne présente une matrice : pièges en lignes, harnais en colonnes, part résolue dans chaque case.

## 9. Contrôles de qualité du corpus

| Contrôle | Règle |
|---|---|
| Résolubilité | une solution de référence (`gv_resoudre.py`) lit les écritures et leur contexte visible, jamais la valeur attendue, applique les règles des sections 3 et 4, et atteint 100 % sur les trois jeux |
| Indice présent | chaque écriture en texte est retrouvée dans la couche texte du PDF ; chaque écriture en image est posée sur la page |
| Aucune ambiguïté sans indice | date numérique non tranchée, unité implicite sans consigne ni gamme, ou leurre égal à la valeur : erreur de génération |
| Étanchéité | aucun piège inédit dans le jeu fourni ; aucun piège vu sur un champ inédit dans le jeu fourni |
| Plancher | le même modèle sans harnais (un appel par document, consignes et exemples dans le message) donne le plancher de la normalisation |
| Relecture humaine | PDF annotés (valeur, leurres, pièges) ; échantillon relu par l'utilisateur avant figement |
| Contamination | noms, référentiels et règles inventés : aucun n'est devinable sans les documents |

## 10. Décisions

| Décision | Choix |
|---|---|
| Règles de format canoniques | section 3 |
| Liste et parts des pièges | sections 4 et 5 |
| Variante de consignes | les deux, en deux recettes |
| Niveau de retour par défaut | niveau 1 |
| Volumes | 40 / 30 / 30 |

Sources : [algorithme de Luhn](https://en.wikipedia.org/wiki/Luhn_algorithm) (consulté le 29/11/2026) ; [caractères confondus par la reconnaissance de caractères](https://www.dynamsoft.com/capture-vision/docs/core/parameters/reference/text-line-specification/confusable-characters-correction.html) (consulté le 29/11/2026) ; [caractères d'apparence identique et normalisation Unicode](https://beta.pkg.go.dev/github.com/Zamiell/confusables) (consulté le 29/11/2026) ; [dimensions de la qualité des données, DAMA](https://www.ibm.com/think/topics/data-quality-dimensions) (consulté le 29/11/2026) ; [RE-Bench, normalisation entre plancher et référence](https://arxiv.org/html/2411.15114v2) (consulté le 29/11/2026).
