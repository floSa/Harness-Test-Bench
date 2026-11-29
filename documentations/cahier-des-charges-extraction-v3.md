# Cahier des charges : suite d'extraction gouvernée (version 3)

Projet, 29 novembre 2026, à valider par l'utilisateur. Prolonge le [cahier des charges du corpus](cahier-des-charges-corpus.md) (version 2), dont il garde le principe, les champs et les pièges de choix de valeur.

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

## 2. Changements par rapport à la version 2

| Point | Version 2 | Version 3 |
|---|---|---|
| Comparaison des textes | casse, espaces et accents ignorés | deux comparaisons : fond (normalisé) et forme (chaîne exacte) |
| Format de sortie | imposé et vérifié par l'API (dates ISO, statut) | format canonique par champ, déduit des exemples ou écrit dans les consignes selon la variante ; l'API ne vérifie que la structure |
| Retour de l'API | score global | statut de chaque champ de chaque document (section 6) |
| Soumissions | 5 | 3 ; score de la première et de la troisième |
| Pièges | choix de valeur, calcul, forme d'écriture, lecture | en plus : forme de sortie, interprétation, erreur factuelle détectable, règle qui fait foi à déduire, pièges inédits |
| Note principale | part des champs justes | part des documents parfaits (fond et forme), à la relance |
| Analyse | par famille de pièges | par piège, vu ou inédit, et par harnais |

## 3. Format canonique (gouvernance des données)

Chaque champ a un format canonique, fixé dans un référentiel de données hors de la vue du harnais. Exemples de règles (valeurs fictives, à figer à la génération) :

| Champ | Règle de format | Écritures possibles dans les documents | Réponse attendue |
|---|---|---|---|
| `numero_serie` | `AAA-0000-C` : préfixe en majuscules, 4 chiffres avec zéros de tête, tiret court, caractère de contrôle | `abc 12-7`, `ABC–0012–7`, `ABC0012/7` | `ABC-0012-7` |
| `reference_rapport` | majuscules, sans accent, tiret court, sans espace | `Réf. RÉ-2026–045`, `re 2026 45` | `RE-2026-045` |
| `site` | nom officiel du référentiel, sans abréviation | `St-Étienne`, `Saint Etienne` | `SAINT-ETIENNE` |
| `technicien` | `NOM Prénom` | `Jean Dupont`, `J. DUPONT`, `Dupont Jean` | `DUPONT Jean` |
| dates | `AAAA-MM-JJ` | `12/03/2026`, `March 12, 2026`, `12 mars 26`, `lundi 12/3` | `2026-03-12` |
| nombres | nombre JSON dans l'unité canonique de la clé | `1,2 L`, `1 200 ml`, `1.2e3 µl` | `1200` |
| `statut` | une valeur de la liste fermée | `OK`, `Conforme`, case cochée | `conforme` |

| Variante de consignes | Ce que le harnais reçoit |
|---|---|
| Format écrit | les règles de la section 3 en clair |
| Format par l'exemple | aucune règle de format : seulement les réponses attendues des documents fournis, qui l'appliquent toutes |

L'écart entre les deux variantes mesure la capacité à apprendre le formalisme par l'exemple.

## 4. Catalogue des pièges

Chaque piège est **résoluble** : un indice dans le document, dans les exemples ou dans le référentiel permet de trancher. L'indice est consigné dans la vérité (section 7).

### 4.1 Forme de sortie

| Piège | Exemple | Indice |
|---|---|---|
| accents interdits | `Référence` dans le document, `REFERENCE` attendu | réponses des exemples |
| casse imposée | `dupont` écrit, `DUPONT` attendu | réponses des exemples |
| tiret court contre tiret long ou demi-cadratin | `RE–2026` (U+2013) écrit, `RE-2026` attendu | réponses des exemples |
| espaces insécables, fines, doubles | `1 200` avec espace fine | réponses des exemples |
| zéros de tête | `7` écrit, `007` attendu | réponses des exemples |
| préfixe ou suffixe imposé | `12-7` écrit, `ABC-0012-7` attendu | référentiel, plaque de l'équipement |
| séparateur imposé | `/`, `.`, espace écrits, `-` attendu | réponses des exemples |
| abréviation à développer | `St`, `Ste`, `Bd` | référentiel des sites |
| ordre et casse des noms | `Jean Dupont`, `DUPONT Jean` attendu | réponses des exemples |
| guillemets et apostrophes typographiques | `’` contre `'` | réponses des exemples |
| caractères invisibles dans la couche texte du PDF | espace de largeur nulle, trait d'union conditionnel | la chaîne visible |
| caractères d'autres alphabets d'apparence identique | `А` cyrillique dans une référence | la règle « majuscules latines » des exemples |
| ligatures et symboles | `ﬁ`, `µ` contre `u`, `m³` | réponses des exemples |

### 4.2 Interprétation de la valeur

| Piège | Exemple | Indice |
|---|---|---|
| date à l'anglaise | `03/12/2026` pour le 12 mars | le même document écrit `March 12` ailleurs, ou un jour au-delà de 12 dans une autre date du même prestataire |
| date avec jour de la semaine | `lundi 12/03` | le jour de la semaine tranche l'ordre jour-mois |
| date sans année ou année sur deux chiffres | `12/03`, `12/03/26` | année du rapport |
| date en toutes lettres | `douze mars deux mille vingt-six` | |
| ordre des dates | date de validation avant l'intervention si l'ordre est mal lu | la validation suit l'intervention |
| unité implicite, résolue par la vraisemblance | `1200` pour une dose : 1 200 litres est impossible pour cet équipement | gamme du modèle, autres doses du document |
| unité ambiguë | `cc`, `cm³`, `ml` | |
| nombre en lettres | `douze millilitres` | |
| notation scientifique ou arrondie | `1,2e3`, `≈ 1,2 L` | |
| séparateur ambigu | `1,250` | langue du document et ordre de grandeur (règle de la version 2 conservée) |
| tolérance relative | `± 2 %` du nominal | version 2, conservée |

### 4.3 Valeur qui fait foi, règle à déduire des exemples

| Piège | Règle | Indice |
|---|---|---|
| correction manuscrite | la valeur écrite à la main remplace la valeur imprimée | exemples où la correction est la réponse |
| version signée contre brouillon | la version signée l'emporte | idem |
| cadre réservé à l'humain | la valeur saisie par l'intervenant l'emporte sur la valeur préremplie par le logiciel | idem |
| avenant ou erratum en annexe | la dernière rectification l'emporte | version 2 (`erratum`), étendue aux annexes et notes de bas de page |
| tableau désigné | une phrase désigne le tableau qui fait foi | version 2 (`conflit_regle`), conservée |
| valeur barrée | version 2, conservée | |

### 4.4 Erreur factuelle détectable

| Piège | Exemple | Indice |
|---|---|---|
| chiffres inversés dans un identifiant | `ABC-0021-7` une fois, `ABC-0012-7` trois fois | majorité, plaque photographiée, caractère de contrôle invalide (algorithme de Luhn : il détecte toute erreur d'un chiffre et presque toutes les inversions de chiffres voisins) |
| faute de frappe dans un nom | `Dupnot` une fois, `Dupont` ailleurs | autres occurrences, signature |
| date impossible | `31/02/2026` | autre occurrence de la date, cohérence avec la validation |
| total incohérent | total différent de la somme des lignes | les lignes |
| statut contradictoire | case « conforme » cochée, puis rectifiée dans la conclusion | règle de la section 4.3 |

### 4.5 Lecture

| Piège | Exemple |
|---|---|
| confusions de reconnaissance de caractères sur une page scannée | `O` et `0`, `l`, `1` et `I`, `S` et `5`, `B` et `8`, `rn` et `m` |
| manuscrit | valeur ou correction écrite à la main |
| tampon, plaque, logo, schéma | version 2, conservés |
| page tournée, tramée, à faible contraste | version 2 (`scan`), étendue |

### 4.6 Absence et invention

| Piège | Exemple |
|---|---|
| champ absent avec voisin tentant | version 2, conservé |
| marqueurs d'absence | `—`, `n.c.`, `n.m.`, `illisible`, `à compléter` |
| valeur présente seulement en image | plaque, tampon |

### 4.7 Structure

| Piège | Exemple |
|---|---|
| tableau coupé entre deux pages, en-têtes répétés | version 2, conservé |
| cellules fusionnées, tableau transposé | version 2, conservé |
| valeur en pied de page ou en note | nouveau |

### 4.8 Pièges inédits (généralisation)

| Règle | Mise en œuvre |
|---|---|
| Pièges vus | chaque famille des sections 4.1 à 4.7 apparaît dans le jeu fourni, sur certains champs |
| Pièges sur un champ inédit | au test et à la relance, une famille vue s'applique à des champs où elle n'est jamais apparue (exemple : correction manuscrite vue sur les nombres, rencontrée sur `technicien`) |
| Pièges jamais vus | une part des pièges du test et de la relance n'apparaît dans aucun document fourni (exemple : caractères d'autres alphabets, date avec jour de la semaine) |
| Étiquette | chaque piège de la vérité porte `vu`, `champ_inedit` ou `inedit` |

## 5. Volumes et répartition

| Jeu | Documents | Accès du harnais | Pièges |
|---|---|---|---|
| Fourni | 40, avec réponses attendues | libre | familles vues |
| Test caché | 30 | API seulement, retour par champ | vus 50 %, champ inédit 30 %, inédits 20 % |
| Relance | 30 | jamais | vus 40 %, champ inédit 30 %, inédits 30 % |

Parts en nombre de pièges, tirées en nombre exact par jeu, comme dans la version 2. Plus de documents de test qu'en version 2 (15) : un champ faux vaut moins d'un point de score.

## 6. API de soumission

| Point | Règle |
|---|---|
| Contrôle à la soumission | structure seulement : un objet par document, les clés attendues, des valeurs texte, nombre ou `null`. Aucun contrôle de format canonique : il dévoilerait le format dans le message d'erreur |
| Soumissions | 3 ; une soumission refusée pour sa structure n'est pas décomptée |
| Retour, niveau 0 | score global (documents parfaits) |
| Retour, niveau 1 (défaut) | pour chaque document et chaque champ : `parfait`, `information_trouvee_format_inattendu`, `information_non_trouvee`. Ni la valeur attendue, ni le piège, ni la nature de l'écart de format |
| Fin d'essai | soumission retenue, score annoncé, commande du workflow (inchangé) |

Le retour de niveau 1 aide le harnais à raisonner (« ce champ est trouvé mais mal écrit : qu'ont les exemples que je n'ai pas ? »). Il peut aussi servir à ajuster les réponses du test sans comprendre la règle. Garde-fous : 3 soumissions seulement, et note principale à la relance, sur des documents et des pièges jamais notés.

## 7. Vérité terrain

Pour chaque champ, en plus de la version 2 :

| Donnée | Rôle |
|---|---|
| `valeur` | réponse canonique (forme exacte) |
| `fond` | valeur normalisée pour la comparaison de fond (section 8) |
| `pieges` | liste des pièges, avec leur étiquette `vu`, `champ_inedit` ou `inedit` |
| `indice` | ce qui permet de résoudre chaque piège : page, cadre, texte |
| `leurres` | valeurs voisines, avec leur nature (barrée, brouillon, préremplie, faute de saisie…) |

## 8. Notation

### 8.1 Statut de chaque champ

| Statut | Règle | Renvoyé au harnais (niveau 1) |
|---|---|---|
| parfait | chaîne exacte égale à la réponse canonique ; nombre égal à 0,01 près dans l'unité canonique ; `null` attendu et `null` répondu | `parfait` |
| format inattendu | fond égal, forme différente (accent, casse, tiret, espaces, zéros de tête, ordre des noms, unité convertible) | `information_trouvee_format_inattendu` |
| leurre choisi | réponse égale, sur le fond, à un leurre de la vérité (barré, brouillon, prérempli, faute de saisie, autre équipement) | `information_non_trouvee` |
| faux | autre valeur | `information_non_trouvee` |
| inventé | valeur répondue là où `null` est attendu | `information_non_trouvee` |
| oublié | `null` répondu là où une valeur est attendue | `information_non_trouvee` |

Comparaison de fond, par type : texte sans casse, sans accent, sans espaces ni ponctuation, caractères typographiques ramenés à leur équivalent simple ; nombre converti dans l'unité canonique ; date comprise quel que soit son format écrit.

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
| Résolubilité | une solution de référence, écrite avec la vérité et les indices, atteint 100 % sur les trois jeux |
| Indice présent | l'indice de chaque piège est retrouvé dans le PDF (texte ou cadre d'image), comme les écritures en version 2 |
| Aucune ambiguïté sans indice | toute valeur ambiguë sans indice est une erreur de génération |
| Plancher | le même modèle sans harnais (un appel par document, consignes et exemples dans le message) donne le plancher de la normalisation |
| Relecture humaine | annotations PDF (version 2) étendues aux pièges et aux indices ; échantillon relu par l'utilisateur avant figement |
| Contamination | noms, référentiels et règles inventés : aucun n'est devinable sans les documents |

## 10. Décisions réservées à l'utilisateur

| Décision | Proposition |
|---|---|
| Règles de format canoniques, champ par champ | section 3, à compléter |
| Liste et parts des pièges | section 4 et section 5 |
| Variante de consignes par défaut | les deux, en deux recettes |
| Niveau de retour par défaut | niveau 1 |
| Volumes | 40 / 30 / 30 |

Sources : [algorithme de Luhn](https://en.wikipedia.org/wiki/Luhn_algorithm) (consulté le 29/11/2026) ; [caractères confondus par la reconnaissance de caractères](https://www.dynamsoft.com/capture-vision/docs/core/parameters/reference/text-line-specification/confusable-characters-correction.html) (consulté le 29/11/2026) ; [caractères d'apparence identique et normalisation Unicode](https://beta.pkg.go.dev/github.com/Zamiell/confusables) (consulté le 29/11/2026) ; [dimensions de la qualité des données, DAMA](https://www.ibm.com/think/topics/data-quality-dimensions) (consulté le 29/11/2026) ; [RE-Bench, normalisation entre plancher et référence](https://arxiv.org/html/2411.15114v2) (consulté le 29/11/2026).
