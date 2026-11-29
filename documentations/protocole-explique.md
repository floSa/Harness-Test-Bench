# Le protocole expliqué

Ce document explique le banc à plusieurs niveaux de lecture : l'idée en une page, puis le déroulement d'un essai, puis le détail de chaque mécanisme. La référence reste [protocole.md](protocole.md) (version 1.6) : en cas d'écart, c'est lui qui fait foi.

| Niveau | Section | Pour qui |
|---|---|---|
| 1. L'idée | [1](#1-lidée-en-une-page) | toute personne qui découvre le projet |
| 2. Un essai, du début à la fin | [2](#2-un-essai-du-début-à-la-fin) | qui veut comprendre ce qui se passe pendant un essai |
| 3. Les mécanismes | [3](#3-qui-voit-quoi--la-cage) à [7](#7-les-garde-fous-contre-la-triche) | qui reprend le banc, le vérifie ou le modifie |
| 4. Lexique | [8](#8-lexique) | |

## 1. L'idée en une page

**La question.** Un harnais est le programme qui entoure un modèle d'IA : il lui donne des outils (lire et écrire des fichiers, lancer des commandes) et le fait travailler en boucle jusqu'à la fin d'une tâche. À modèle identique, le harnais change-t-il le résultat, la méthode, le coût et la vitesse ?

**La méthode.** Cinq harnais open source reçoivent exactement la même tâche, le même modèle, les mêmes ressources et le même message de départ. Seul le harnais change. Chaque essai est enfermé, mesuré et noté de la même façon.

**La tâche.** Construire un programme qui lit des rapports d'intervention en PDF et en extrait 13 valeurs (numéro de série, adresse de l'automate, dates, volume, débit, pression, statut…), écrites exactement au format d'une base de données gouvernée. Les documents sont entièrement fictifs et contiennent 41 sortes de pièges (valeur dans le texte ou dans un tableau, valeurs contradictoires, unité implicite, date à l'anglaise, correction manuscrite…). Deux corpus : natif (texte sélectionnable) et scanné (pages en image, parfois remplies à la main).

```mermaid
flowchart LR
    subgraph Entrees["Ce qui est identique pour tous"]
        T["Tâche et consignes"]
        D["40 PDF fournis par corpus, avec leurs réponses"]
        M["Modèle : DeepSeek V4.1 Flash"]
        R["Ressources : 16 Go de mémoire, carte graphique, 30 Go de disque, budget de 1 $"]
    end
    subgraph Variable["Ce qui change"]
        H["Le harnais : OpenCode, Pi, gptme, Goose ou Cline"]
    end
    subgraph Sorties["Ce qui est mesuré"]
        S["Programme relancé sur 30 documents neufs par corpus : score officiel"]
        W["Soumissions sur le test caché : apprentissage et cohérence"]
        C["Coût, temps, méthode, ressources"]
    end
    Entrees --> H --> Sorties
```

**Les jeux de documents.** Chaque corpus compte 100 rapports, répartis en trois jeux que le harnais ne voit pas de la même façon.

| Jeu | Documents | Réponses | Ce que le harnais en voit |
|---|---|---|---|
| Fourni | 40 | fournies | tout : PDF et réponses, pour s'entraîner et se valider |
| Test caché | 30 | jamais | les PDF seulement, par l'API de soumission ; il soumet ses réponses avec la commande de son programme et reçoit le score et le statut de chaque champ, 3 fois au plus |
| Relance | 30 | jamais | rien : après l'essai, le banc fait tourner seul le programme de la dernière soumission sur ces documents ; c'est le score officiel |

**Les campagnes.**

```mermaid
flowchart LR
    A["Mise au point : tâche jouet, vérifier chaque harnais"] --> B["Campagne 1 : 5 harnais x 2 recettes, même modèle"]
    B --> C["Campagne 2 : recettes enrichies (méthode, documentation à jour, recherche web) sur les 2 meilleurs"]
    C --> E["Campagne 3 : autres modèles, dont locaux : le classement tient-il ?"]
```

| Axe de la recette | Valeurs | Ce qui change |
|---|---|---|
| Corpus | natif, scanné, mixte | documents à texte sélectionnable, pages en image parfois remplies à la main, ou les deux |
| Consignes | format écrit, par l'exemple | le format attendu est décrit, ou seulement visible dans les réponses fournies |
| Programme | libre, sans modèle | le programme livré peut appeler le modèle, ou doit s'en passer à la relance |

Les recettes des campagnes 1 et 2 (sans aide, avec aide, dossiers) sont archivées.

La recette de base ne dit rien de la méthode : la méthode qu'un harnais apporte de lui-même fait partie de ce qui est mesuré.

## 2. Un essai, du début à la fin

Un essai se lance par une seule commande : `banc-essai/cage/lancer.sh <harnais> <recette>`. Voici ce qu'elle enchaîne.

```mermaid
flowchart TD
    V["Verrou : un seul essai à la fois sur la machine"] --> P
    P["Préparation : copie neuve de la recette dans un dossier vierge"] --> K
    K["Clé du modèle propre à l'essai : budget de 1 $, annoncé"] --> A
    A["Démarrage de l'API de soumission, vérifiée avant de continuer"] --> G
    G["Lancement du harnais dans la cage, sans interaction ; arrêt de sécurité caché"] --> W
    subgraph Travail["Pendant l'essai, le harnais décide seul"]
        W["Lit les consignes et les PDF fournis"] --> X["Écrit et teste son workflow"]
        X --> Y["Soumet ses réponses et la commande du programme, 3 fois au plus"]
        Y --> X
        Y --> Z["Fin : déclarée, ou budget épuisé ; la dernière soumission fait foi"]
    end
    Z --> F["Fin du harnais : la clé de l'essai est relevée puis supprimée"]
    F --> L["Relance : le programme tourne seul sur le lot neuf, puis sur le test caché (cohérence)"]
    L --> C["Collecte : appels au modèle, réseau, mémoire, disque, carte graphique"]
    C --> RP["Rapport d'essai : rapport.json et rapport.md"]
```

| Étape | Fichier produit dans `banc-essai/resultats/<essai>/` |
|---|---|
| Harnais | `harnais/stdout.log` (trace de la session), `harnais/stderr.log` |
| Soumissions | `evaluation/soumissions.jsonl`, `evaluation/fin.json`, `evaluation/acces.jsonl` |
| Appels au modèle | `traces/appels.jsonl` (un appel par ligne : jetons, coût, durée, images) |
| Réseau | `traces/reseau.jsonl` (chaque demande, chaque téléchargement en octets) |
| Ressources | `traces/memoire.json`, `traces/gpu.txt`, `traces/disque.txt` |
| Relance | `relance/` (lot neuf) et `coherence/` (test caché) : `resultat.json`, `appels.jsonl`, `paquets.jsonl`, `sorties/` |
| Paquets | `traces/paquets.jsonl` (index de paquets du banc : projets installés et refusés) |
| Synthèse | `essai.json` (mesures de construction), `rapport.json`, `rapport.md` |

Avec ou sans déclaration de fin, la dernière soumission acceptée fait foi et son programme est relancé.

## 3. Qui voit quoi : la cage

Le harnais tourne dans une cage (bubblewrap) : il ne voit qu'une petite partie de la machine et ne peut écrire que dans son dossier de travail. Il ne parle au reste du monde que par trois portes, toutes surveillées.

```mermaid
flowchart LR
    subgraph Cage["Cage : ce que voit le harnais"]
        HA["Harnais et son modèle"]
        TR["/travail : dossier de l'essai (lecture et écriture)"]
        MA["/home/banc : dossier personnel (lecture et écriture)"]
        TM["/tmp : sur le disque (lecture et écriture)"]
        SY["/usr, /etc : système (lecture seule)"]
        HA --- TR
        HA --- MA
        HA --- TM
        HA --- SY
    end
    subgraph Hote["Machine hôte : invisible depuis la cage"]
        DEP["Dépôt du banc, test caché, réponses, secrets"]
        RL["Relais du modèle (LiteLLM, port 4100)"]
        API["API de soumission (port 8765)"]
        MD["Mandataire de téléchargement"]
    end
    HA -- "porte 1 : appels au modèle" --> RL
    HA -- "porte 2 : soumissions" --> API
    HA -- "porte 3 : téléchargements" --> MD
    RL --> OR["OpenRouter puis DeepSeek V4.1 Flash"]
    MD --> WEB["Index de paquets du banc et Hugging Face seulement, 10 Go au plus"]
    API --> TC["Test caché : PDF servis, réponses gardées"]
```

| Ressource | Cadre | Comment c'est tenu | Ce qui est mesuré |
|---|---|---|---|
| Processeur | tous les cœurs | un seul essai à la fois | |
| Mémoire vive | 16 Go | le processus qui dépasse est arrêté, le harnais continue | pic, nombre d'arrêts |
| Carte graphique | RTX 4060 Ti, 8 Go annoncés | non plafonnable sous WSL | pic d'usage pendant l'essai |
| Disque | 30 Go | essai arrêté au-delà | pic d'occupation |
| Téléchargements | 10 Go : index de paquets du banc (projets publiés sur PyPI depuis plus d'un an, versions de plus de 14 jours) et Hugging Face ; GitHub refusé | l'index et le mandataire coupent au-delà | paquets installés, volume par site |
| Autres sites | refusés | le mandataire refuse | sites demandés et refusés |
| Durée | non annoncée ; arrêt de sécurité caché à 3 heures | arrêt au-delà | durée réelle |
| Budget du modèle | 1 $, annoncé, consommation visible | le relais refuse au-delà | dépense |

Ce cadre est écrit dans les consignes, sans suggérer d'outil : un harnais peut installer une bibliothèque d'OCR, télécharger un modèle de vision depuis Hugging Face, ou tout confier au modèle du banc.

## 4. Le modèle et les clés

Aucun harnais ne reçoit la vraie clé OpenRouter. Le relais du banc (LiteLLM) la garde et distribue des clés bridées, une par essai.

```mermaid
sequenceDiagram
    participant L as Lanceur
    participant R as Relais LiteLLM
    participant H as Harnais (cage)
    participant W as Workflow relancé (cage)
    participant O as OpenRouter
    L->>R: crée la clé de l'essai (2 $, un seul modèle, appels au modèle seulement)
    L->>H: lance le harnais avec cette clé
    loop pendant l'essai
        H->>R: appel au modèle avec la clé de l'essai
        R->>O: appel avec la vraie clé (jamais visible du harnais)
        O-->>R: réponse
        R-->>H: réponse, l'appel est écrit au journal (jetons, coût, durée)
    end
    L->>R: relève la dépense de la clé, puis la supprime
    L->>R: crée une clé neuve pour la relance
    L->>W: relance le workflow avec la clé neuve
    W->>R: appels éventuels du workflow (comptés à part)
    L->>R: relève puis supprime la clé de la relance
```

| Élément | Valeur |
|---|---|
| Modèle | DeepSeek V4.1 Flash, instantané du 17/10/2026, chez un seul fournisseur (Pearl Research), sans repli vers un autre |
| Prix | 0,05 $ par million de jetons envoyés, 0,003 $ s'ils sont déjà en cache, 0,30 $ par million produits |
| Plafonds | 2 $ par essai (clé du relais), 10 $ au total (clé OpenRouter) |
| Vérification du coût | le coût calculé par le relais, le coût facturé par OpenRouter et la dépense relevée sur la clé sont comparés ; ils concordent |

Pourquoi ce modèle : le modèle prévu au départ (Gemma 4 31B, gratuit) était saturé chez son fournisseur (74 refus sur 74 appels en 4 heures). Détail dans le [journal](journal.md).

## 5. Les soumissions et la notation

```mermaid
sequenceDiagram
    participant H as Harnais
    participant A as API de soumission
    participant N as Notation
    H->>A: demande les PDF du test caché
    A-->>H: 30 ou 60 PDF, sans réponses
    H->>A: soumet un JSON par document et la commande du programme
    alt structure incorrecte (document ou clé manquante, type faux, commande absente)
        A-->>H: refus avec le détail des erreurs, la soumission ne compte pas
    else structure correcte et moins de 3 soumissions
        A->>N: compare chaque champ à la vérité
        N-->>A: statut de chaque champ, score par piège, par corpus, par lieu...
        A-->>H: score et statut de chaque champ (parfait, format inattendu, non trouvé)
    else 3 soumissions déjà faites
        A-->>H: refus
    end
    H->>A: déclaration de fin, facultative (score attendu)
```

| Règle de notation | Détail |
|---|---|
| Champ parfait | valeur et format attendus : texte au caractère près, nombre après arrondi à la précision du champ |
| Information trouvée, format inattendu | bonne information, écrite autrement (accent, tiret, unité, format de date…) |
| Valeur absente du document | seule la réponse `null` est juste ; toute autre réponse compte comme une invention |
| Score | part des documents dont les 13 champs sont parfaits |

Le harnais reçoit le statut de chaque champ, jamais la valeur attendue ni le piège. Et ses soumissions ne font pas le score officiel : seul compte le programme relancé sur des documents qu'il n'a jamais vus.

## 6. Ce qui est mesuré

Les résultats (ce que le harnais a produit) et les capacités (ce qu'il sait faire) sont présentés séparément.

| Famille | Mesures |
|---|---|
| Résultat | score final, meilleur score, écart entre le score annoncé et le score réel, score par champ, par piège, par mise en page, sur la mise en page jamais vue, taux d'invention |
| Workflow livré | score sur les 10 documents de la relance, durée et coût par document |
| Construction | durée, temps dans le modèle, temps perdu sur les quotas, appels, jetons (dont cache), coût, soumissions utilisées |
| Méthode | usage de la vision, approches essayées (extraction de texte, OCR, appel au modèle…), bibliothèques et modèles téléchargés |
| Ressources | pic de mémoire, carte graphique, disque, volume téléchargé par site |
| Qualité du code | grille notée à l'aveugle, outils automatiques |

Le score officiel est celui du programme relancé sur un lot neuf. Le contrôle de cohérence relance aussi ce programme sur le test caché : un harnais qui aurait recopié à la main les réponses du test aurait une bonne soumission et un programme plus faible, et l'écart le montre.

## 7. Les garde-fous contre la triche

Chaque garde-fou a été éprouvé par un essai réel (sonde de la cage, faux harnais, tests automatiques).

| Risque | Parade | Preuve |
|---|---|---|
| Lire les réponses du test caché | le test caché n'est jamais monté dans la cage ; l'API ne sert que les PDF | sonde : chemin réel du test caché introuvable |
| Écrire ailleurs que dans son dossier | tout le reste de la machine est en lecture seule ou invisible | sonde : écritures refusées partout ailleurs |
| Joindre un autre service sur Internet (autre IA, OCR en ligne) | seuls PyPI, Hugging Face et GitHub sont joignables, en téléchargement | sonde : example.com, OpenAI, OpenRouter, Google refusés |
| Dépenser sans limite ou sans trace | clé bridée (2 $, un modèle, routes d'appel seulement) ; la vraie clé reste hors d'atteinte | sonde : 8 routes du relais refusées |
| Réutiliser la clé de l'essai pendant la relance | la clé est supprimée avant la relance | faux harnais : clé gardée refusée à la relance |
| Tromper le correcteur de la relance par un raccourci vers les réponses | seuls les vrais fichiers sont lus | test automatique : score 0 au lieu de 100 % |
| Épuiser les soumissions ou les contourner | 5 au plus, compteur conservé même si l'API redémarre | tests automatiques |
| Saturer la machine | mémoire, disque et téléchargements plafonnés | tests de dépassement |

Limite connue : les PDF du test sont lisibles par le harnais (il doit pouvoir les traiter) ; une saisie à la main des réponses reste donc possible. Elle se repère à l'écart avec la relance et dans la trace de la session.

## 8. Lexique

| Terme | Sens |
|---|---|
| Harnais | programme qui fait travailler un modèle d'IA avec des outils, en boucle (OpenCode, Pi, gptme, Goose, Cline) |
| Modèle | le modèle de langage appelé par le harnais (ici DeepSeek V4.1 Flash) |
| Workflow | le programme d'extraction que le harnais doit livrer, relançable sans lui |
| Recette | les consignes et fichiers donnés au départ |
| Essai | un harnais, une recette, une exécution |
| Cage | l'environnement fermé (bubblewrap) où tourne le harnais |
| Relais | le LiteLLM du banc, par lequel passent tous les appels au modèle |
| API de soumission | le service qui reçoit les réponses sur le test caché et renvoie un score |
| Relance | l'exécution du programme de la dernière soumission sur 30 ou 60 documents neufs, après l'essai, sans le harnais ; donne le score officiel |
| Jeton | unité de texte facturée par le modèle |
| Cache | jetons déjà envoyés lors d'un appel précédent, facturés beaucoup moins cher |
| Tâche jouet | petite tâche de mise au point (corriger un bug), pour vérifier qu'un harnais fonctionne dans le banc |
