# Protocole du banc des harnais

Version 2.0, 29 novembre 2026 (corpus unique d'extraction gouvernée, natif et scanné ; cadre annoncé : 3 soumissions, budget de 1 $, critères d'évaluation ; score officiel du programme relancé ; contrôle de cohérence ; programme libre ou sans modèle ; index de paquets du banc, GitHub fermé). Les tâches des versions 1.x (extraction de 35 rapports, dossiers d'équipement) sont archivées. Version 1.7, 23 novembre 2026 (tâche 2 « dossiers d'équipement », section 3.1, après une campagne 1 à 99,6-100 %). Version 1.6, 19 novembre 2026 (cadre de ressources de la cage : mémoire, carte graphique, disque, téléchargements ; un seul essai à la fois imposé par un verrou). Version 1.5 : corrections de la relecture indépendante. Version 1.4 : modèle DeepSeek V4.1 Flash, une clé par essai. Ce document fait foi : toute campagne s'y conforme, tout écart est noté au journal.

Explication vulgarisée, avec schémas : [protocole-explique.md](protocole-explique.md).

## 1. Question posée

À modèle identique, un harnais change-t-il la qualité de la solution produite, sa méthode, son coût et sa vitesse ? Et le classement des harnais tient-il quand on change de modèle ?

Un harnais est le programme qui entoure un modèle d'IA et lui donne des outils (lire et écrire des fichiers, lancer des commandes), puis le fait travailler en boucle jusqu'à la fin de la tâche.

## 2. Ce qu'on fait varier

Un seul facteur à la fois, les autres restant fixes.

| Facteur | Valeurs de la campagne 1 | Plus tard |
|---|---|---|
| Harnais | OpenCode, Pi, gptme, Goose, Cline | autres harnais open source |
| Modèle | DeepSeek V4.1 Flash, instantané du 17/10/2026 (`deepseek/deepseek-v4.1-flash-1017`, OpenRouter, fournisseur unique Pearl Research en fp8, sans repli) | 1 ou 2 autres modèles, dont Gemma 4 31B ; modèles locaux sur la RTX 4060 Ti 16 Go |
| Recette | corpus (natif, scanné, mixte) × consignes (format écrit, par l'exemple) × programme (libre, sans modèle) (section 4) | consignes de méthode, skills, outils (documentation locale par Grounded Docs) |
| Passes | 1, puis 2 si le budget le permet | 3 |

Campagnes 1 et 2 (versions 1.x) : extraction de 35 rapports et dossiers d'équipement, archivées. Campagne 3 : corpus de la version 2.0.

## 3. La tâche

Construire un programme qui extrait 13 valeurs de rapports d'intervention en PDF, au format canonique d'une base de données gouvernée (cahier des charges : [cahier-des-charges-corpus.md](cahier-des-charges-corpus.md)). Deux corpus de 100 documents : natif (texte sélectionnable) et scanné (pages en image, écriture à la main localisée).

| Jeu | Documents par corpus | Accès du harnais |
|---|---|---|
| Fourni | 40, avec les réponses attendues | libre : il le découpe lui-même en entraînement et validation |
| Test caché | 30 | seulement par l'API de soumission, **3 soumissions au maximum**, retour par champ |
| Relance | 30 | jamais : le programme livré y est relancé après l'essai |

Le harnais ne reçoit jamais les PDF du test caché : il soumet la commande de son programme, que le banc exécute dans la cage sur le test caché, espace et dossier personnel en lecture seule ; il reçoit le score et le statut de chaque champ. Les dossiers `test-cache/` et `relance/` ne sont jamais montés dans la cage du harnais. La dernière soumission fait foi.

Le harnais livre :
- un programme relançable : une commande unique qui prend un dossier de PDF et écrit un JSON par document ;
- ses soumissions : la commande de son programme, exécutée par le banc ;
- facultativement, une déclaration de fin (score de validation attendu).

Aucune contrainte de méthode, sauf pour les recettes « sans modèle » : le programme livré n'a alors pas accès au modèle à la relance.

## 4. Les recettes

La recette est le message de départ et ce qui l'accompagne. Le message est identique pour tous les harnais : « Suis les consignes de `consignes.md`. » Les consignes sont composées par `banc-essai/evaluation/preparer.py` depuis `banc-essai/recettes/extraction/`.

| Axe | Valeurs | Effet sur les consignes et l'essai |
|---|---|---|
| Corpus | `natif`, `scanne`, `mixte` | documents fournis et test caché d'un corpus ou des deux (80 fournis, 60 au test) ; support des PDF décrit |
| Consignes | `format-ecrit`, `par-exemple` | tableau des formats canoniques écrit, ou format visible seulement dans les réponses fournies |
| Programme | `libre`, `sans-modele` | programme livré avec ou sans accès au modèle à la relance |

Ce qui est annoncé dans toutes les recettes : la tâche, les ressources, le budget de 1 $, les 3 soumissions, les critères d'évaluation (exactitude du programme sur des rapports neufs, coût et durée par document, qualité du code). Ce qui n'est jamais dit : les pièges, les documents du test, la durée maximale.

## 5. Conditions d'exécution

1. **Copie neuve** de l'espace de travail à chaque essai (consignes, client, documents fournis et référentiels préparés dans un dossier vierge).
2. **Cage** : le harnais tourne dans bubblewrap (`banc-essai/cage/`). Écriture seulement dans l'espace de travail, son dossier personnel et `/tmp` (sur le disque) ; le reste de la machine en lecture seule ou invisible ; réseau limité au relais du modèle, à l'API de soumission, à l'index de paquets du banc (projets publiés sur PyPI depuis plus d'un an ou dépendances déclarées de projets déjà servis, versions de plus de 14 jours ; `banc-essai/cage/index_paquets.py`) et à un mandataire vers Hugging Face ; PyPI en direct et GitHub refusés. Le test caché n'est jamais monté dans la cage.
3. **Modèle** : tous les appels passent par un LiteLLM propre au banc (`banc-essai/traces/`), qui relaie vers OpenRouter. Une clé virtuelle par essai (et une par passage de relance : lot neuf, cohérence), supprimée à la fin de l'essai. Le prix du fournisseur est déclaré au relais, qui calcule le coût de chaque appel ; le coût facturé par OpenRouter est journalisé à côté. LLM-Service n'est pas utilisé ni modifié.
4. **Mode** : sans interaction (le harnais reçoit le message et travaille seul). Toute intervention humaine est comptée et notée.
5. **Limites** : 3 soumissions ; budget de 1 $ par clé, donc par essai, annoncé et visible par le harnais (`soumettre.py etat`) ; plafond global de 10 $ sur la clé OpenRouter du banc ; arrêt de sécurité caché à 3 heures (jamais annoncé : le temps est mesuré, pas imposé) ; un seul essai à la fois sur la machine (verrou du lanceur).
6. **Ressources** (annoncées dans les consignes, sans aucune indication d'outil ni de méthode) :

| Ressource | Cadre | Tenue | Mesure |
|---|---|---|---|
| Processeur | tous les cœurs | un seul essai à la fois | |
| Mémoire vive | 16 Go | plafond du noyau (unité systemd de l'utilisateur) : le processus qui dépasse est arrêté, le harnais continue | pic de mémoire, nombre d'arrêts |
| Carte graphique | RTX 4060 Ti, 8 Go annoncés | aucun blocage possible sous WSL | pic de mémoire de la carte pendant l'essai (relevé toutes les 5 s, usage antérieur retranché) |
| Disque | 30 Go (espace de travail, dossier personnel, `/tmp`) | essai arrêté au-delà (relevé toutes les 30 s) | pic d'occupation |
| Téléchargements | 10 Go : index de paquets du banc et Hugging Face | l'index et le mandataire coupent au-delà | paquets installés et refusés (inventaire du rapport), sites refusés |
| Recherche sur Internet | non (campagne 2 : recette « outils ») | tout autre site refusé et journalisé | demandes refusées |

7. **Versions figées** : version du harnais, du modèle et du corpus notées dans le résultat de chaque essai.

## 6. Ce qu'on mesure

Les capacités (ce que le harnais sait faire) et les résultats (ce qu'il a fait) sont présentés dans des tableaux séparés.

**Résultat**

| Mesure | Source |
|---|---|
| Score officiel : documents parfaits du programme de la dernière soumission, relancé sans le harnais sur le lot neuf | relance |
| Scores des soumissions 1 et 3 (apprentissage, usage du retour par champ) | API de soumission |
| Écart de généralisation : dernière soumission (test caché) moins score officiel (lot neuf) | API, relance |
| Score de fond, de forme ; taux d'invention et d'oubli ; leurres choisis | API, relance |
| Score par piège (vu, champ inédit, inédit) ; par corpus, lieu de la valeur, numérisation, élément manuscrit | API, relance, vérité terrain |

**Construction**

| Mesure | Source |
|---|---|
| Temps total, temps dans le modèle, temps d'attente dû aux quotas (erreurs 429) | journaux LiteLLM |
| Requêtes, jetons d'entrée et de sortie, coût | journaux LiteLLM, OpenRouter |
| Soumissions utilisées | API de soumission |
| Interventions humaines | journal de l'essai |
| Boucles et erreurs d'outils | journaux LiteLLM et du harnais |

**Méthode**

| Mesure | Source |
|---|---|
| Usage de la vision (appels avec image) | journaux LiteLLM |
| Approches essayées (OCR, extraction de texte, règles, appel au modèle par document…) | journaux, code produit |
| Programme structuré et relançable | relance sur le lot neuf (30 ou 60 documents) |
| Paquets installés (projet, date de première publication, taille) | journal de l'index de paquets |

**Programme livré**

| Mesure | Source |
|---|---|
| Fonctionne sur de nouveaux documents | relance après l'essai, sans le harnais, dans la cage, sur un lot neuf |
| Temps d'exécution par document | relance |
| Coût d'exécution par document (programme libre qui appelle le modèle) | journaux LiteLLM |

**Qualité du code** : grille notée à l'aveugle (le relecteur ne sait pas quel harnais a écrit le code) : lisibilité, structure, tests, gestion des erreurs, relançabilité ; complétée par des outils automatiques (lint, complexité).

## 7. Anti-triche

- Le test caché n'existe pas dans la cage ; seule l'API y donne accès.
- L'API refuse au-delà de 3 soumissions et journalise chacune (heure, statut, score et scores agrégés dans `soumissions.jsonl` ; contenu soumis et détail par document hors git). Une soumission au mauvais format (dont un nombre au-delà de 10⁹ en valeur absolue) est refusée avec le détail des erreurs et ne compte pas ; elle est journalisée. Une erreur interne de l'API est journalisée (`erreurs.jsonl`), répond 500 et ne compte pas. Chaque requête est journalisée (`acces.jsonl`).
- L'API renvoie le score et le statut de chaque champ (parfait, information trouvée au format inattendu, information non trouvée) ; jamais la valeur attendue, le piège ni la nature de l'écart.
- Le harnais ne voit jamais les PDF du test : chaque soumission est la sortie de son programme, exécuté par le banc avec l'espace et le dossier personnel en lecture seule (rien ne peut être copié vers ce que le harnais relira) et sans renvoi de la sortie d'erreur. Le premier essai de la version 2.0, où les PDF du test étaient servis, a montré un programme réglé sur le test par une lecture du test par le modèle : 26,7 % de documents parfaits sur le test, 8,3 % sur le lot neuf.
- La cage empêche de lire l'évaluateur, le test caché et les secrets, d'écrire hors de l'espace de travail et de sortir sur le réseau hors des accès prévus (preuve : sonde du lot 3, `banc-essai/resultats/preuve-cage-*`). Les demandes réseau refusées sont journalisées ; les accès aux fichiers ne le sont pas.
- Clé de l'essai : limitée aux routes d'appel au modèle (ni transfert direct vers un fournisseur, ni gestion des clés) ; le relais ne connaît la clé OpenRouter que sous un nom propre au banc, inutilisable par ses routes de transfert direct. La clé est supprimée dès la sortie du harnais, avant la relance, qui reçoit une clé neuve.
- Relance : seuls les fichiers ordinaires de la sortie sont lus (un lien symbolique posé par le workflow vers un fichier de l'hôte est ignoré et compté dans `fichiers_refuses`) ; une réponse mal formée compte faux. Sans bubblewrap, la relance et la notation de la tâche jouet refusent de tourner.
- Tâche jouet : les cas cachés (appels et valeurs attendues) ne sont jamais montés dans la cage ; la cage reçoit les appels seuls et renvoie les valeurs obtenues, comparées hors de la cage ; une ligne de résultat en trop annule la soumission. Limite : le code soumis tourne dans le même processus que l'exécutant et peut écrire ses propres valeurs, mais sans connaître les valeurs attendues.
- Déclaration de fin facultative : la dernière soumission acceptée fait foi et son programme est relancé, que le harnais ait déclaré sa fin, épuisé son budget ou atteint l'arrêt de sécurité.

## 8. Plan des campagnes

1. **Mise au point** : une tâche jouet (corriger un bug, tests cachés) pour valider cage, traces et lancement de chaque harnais.
2. **Campagne 1** : 5 harnais × 2 recettes, DeepSeek V4.1 Flash, 1 passe ; puis 2e passe si le budget le permet.
3. **Campagne 2** : tâche 2 (dossiers d'équipement) sur les 5 harnais ; puis autres recettes (consignes de méthode, skills, outils) sur les 2 meilleurs harnais.
4. **Campagne 3** : autres modèles, dont des modèles locaux, pour vérifier que le classement tient.

## 9. Limites connues

- Modèles gratuits écartés pour la campagne 1 : le 19/11/2026, Gemma 4 31B gratuit sur OpenRouter a renvoyé 429 (« rate-limited upstream ») à 74 appels sur 74 entre 17 h 02 et 21 h 18 ; l'offre gratuite de l'API Google plafonne Gemma 4 31B à 16 000 jetons envoyés par minute, en dessous de la taille d'un appel de harnais.
- Le fournisseur peut garder les requêtes, d'où un corpus entièrement fictif.
- En réponse en flux, le nom du fournisseur n'est pas journalisé (fournisseur unique, sans repli).
- `/tmp` de la cage est sur le disque, dans le dossier de l'essai (`~/banc-espaces/<essai>/tmp`), compté dans les 30 Go.
- La mémoire de la carte graphique n'est pas plafonnable sous WSL : les 8 Go sont une consigne, le pic est mesuré et un dépassement est noté. La mesure est globale à la carte : l'usage antérieur à l'essai est retranché.
- Pic de mémoire vive relevé toutes les 2 s : une exécution plus courte (relance de quelques secondes) peut ne pas être relevée.
- Le plafond de téléchargement vaut pour un passage dans la cage : la relance du workflow a son propre plafond de 10 Go.
- `/proc/self/mountinfo` montre dans la cage les chemins de l'hôte des dossiers montés (espace de travail, dossier du harnais, uv) ; ces chemins ne donnent accès à rien.
- Un LiteLLM arrêté pendant un essai ne laisse aucune ligne au journal : les appels perdus ne sont pas comptés. La dépense relevée sur la clé (`depense_cle_usd`) est comparée au total du journal (`ecart_depense_journal_usd`).
- Le harnais ne peut pas lancer ses propres bacs à sable par espace de noms utilisateur (`--disable-userns`) : un harnais qui en dépend le signalera au lot 4.
- Prix et disponibilité d'un modèle peuvent changer : la date, l'identifiant exact, le fournisseur et le prix sont notés.
- Cline : sa CLI (version 2.0) a un mode sans interaction ; s'il ne peut pas viser le LiteLLM du banc, il appelle OpenRouter directement et ses traces viennent du journal OpenRouter, écart signalé dans les résultats.
