# Skill extraction-documents : mode d'emploi

Un agent de code (Claude Code, OpenCode, Antigravity) construit, essai après essai, un programme qui
extrait des champs de documents et les écrit en JSON. Ce document s'adresse à la personne qui pose
le problème et règle l'essai. `SKILL.md` s'adresse à l'agent.

## Les trois fichiers à modifier

| Fichier | Rôle | Ce qu'on y écrit |
|---|---|---|
| `configuration.yaml` | les règles : ce que l'agent peut, doit et ne doit pas faire | chemins des documents, imposé, interdit, modèles, mesure de la dépense, production, arrêt |
| `extraction.md` | le problème : ce qu'on cherche | contexte, réglages, consignes générales, tableau des champs |
| `SKILL.md`, section 4 | la recette : consignes supplémentaires sur la façon de travailler | une rubrique par session |

Tout le reste est écrit par les scripts ou par l'agent.

## Arborescence

```
mon-projet/
├── configuration.yaml                       [À REMPLIR]
├── extraction.md                            [À REMPLIR]
├── .agents/skills/extraction-documents/     le skill, copié dans le projet
│   ├── SKILL.md                             [SECTION 4 À REMPLIR] la recette
│   ├── README.md                            ce mode d'emploi
│   ├── scripts/                             [NE PAS MODIFIER]
│   ├── references/                          [NE PAS MODIFIER] détails de méthode pour l'agent
│   └── modeles/                             [NE PAS MODIFIER] fichiers vierges
├── .claude/skills/extraction-documents      lien vers la copie ci-dessus, pour Claude Code
└── sortie/                                  [ÉCRIT PAR L'AGENT] voir references/structure-sortie.md
```

Les documents restent où ils sont : `configuration.yaml` donne leurs chemins.

## Mise en route

1. Installer le skill dans le projet :

   ```bash
   python3 <chemin du skill>/scripts/installer.py <dossier du projet>
   ```

   Le script copie le skill dans `.agents/skills/` (lu par OpenCode et Antigravity), crée le lien
   `.claude/skills/` (lu par Claude Code) et copie les deux fichiers vierges dans le projet.
2. Remplir `configuration.yaml` et `extraction.md`. Chaque réglage est expliqué en commentaire.
3. Vérifier, facultatif (l'agent le fait aussi) :

   ```bash
   uv run .agents/skills/extraction-documents/scripts/verifier_configuration.py
   ```

4. Ouvrir le harnais dans le dossier du projet et demander : « Fais l'extraction décrite dans
   extraction.md ».

S'il manque une information, l'agent pose les questions une par une et complète les fichiers ; il ne
lance rien avant une configuration valide.

## Ce qu'on reçoit

| Fichier | Contenu |
|---|---|
| `sortie/programme/` | le programme livré, avec son README : `uv run extraire.py <entree> <sortie>` |
| `sortie/rapport.md` | score en validation et sur le test, déroulé, erreurs restantes, écarts aux règles |
| `sortie/journal.md` | une ligne par essai : changement, score, durée, version de la recette |
| `sortie/essais/essai-NN/erreurs.csv` | chaque champ faux de chaque document, attendu et obtenu |

## Régler l'essai

| Besoin | Où |
|---|---|
| Changer les documents, le test | `configuration.yaml`, bloc `documents` |
| Imposer ou interdire un paquet, un outil, un site | blocs `impose` et `interdit` ; tout le reste est libre |
| Permettre un modèle, à la construction ou dans le programme livré | bloc `modeles` |
| Mesurer et plafonner la dépense | bloc `consommation` (voir ci-dessous) et `arret.budget_dollars` |
| Décrire la machine de production | bloc `production` |
| Changer les critères d'arrêt | bloc `arret` |
| Ajouter un champ, préciser un format ou une unité | tableau de `extraction.md` |
| Donner une aide du métier sur un champ | colonne « où le trouver » de `extraction.md` |
| Donner une consigne qui touche plusieurs champs | section « Consignes générales » de `extraction.md` |
| Changer la façon de travailler de l'agent | section 4 de `SKILL.md`, une rubrique datée par session |

## Mesurer la dépense

La dépense se lit chez le fournisseur du modèle, pas dans le harnais : la mesure est alors la même
quel que soit le harnais.

| `consommation.source` | Mesure | Arrêt garanti |
|---|---|---|
| `litellm` | relais LiteLLM : dépense de la clé (`/key/info`) | oui, si la clé est créée avec un plafond (`max_budget`) |
| `openrouter` | dépense de la clé (`/api/v1/key`) | oui, si la clé est créée avec une limite de crédit |
| `commande` | une commande qui affiche la dépense | selon la commande |
| `aucune` | non mesurée : l'arrêt repose sur la durée et les essais | non |

Recommandation : une clé par essai, plafonnée au budget. Le plafond arrête l'essai même si l'agent
ne consulte pas sa consommation.

## Ce que les scripts contrôlent, et ce qu'ils ne font que constater

| Règle | Effet |
|---|---|
| Configuration incomplète | bloquant : l'agent pose les questions avant tout lancement |
| Test évalué une seule fois | bloquant : `evaluer.py` refuse un second passage ; l'empreinte du test est enregistrée au départ |
| Modèle interdit dans le programme livré | bloquant à l'évaluation : les clés sont retirées de l'environnement du programme |
| Plafond de dépense | bloquant si la clé est plafonnée chez le fournisseur ; sinon constaté par `consommation.py` |
| Paquets interdits ou imposés, outils imposés, réseau en production | constaté à la fin par `controler_livrable.py` |
| Lecture du test avant la fin | non contrôlable hors d'une cage : consigne de `SKILL.md` |

## Comparaison des valeurs

| Type (`extraction.md`) | Juste si |
|---|---|
| `texte` | identique au caractère près (espaces de début et de fin ignorés) |
| `texte_souple` | identique sans tenir compte des majuscules, des accents ni des espaces |
| `nombre` | nombre JSON, égal après arrondi à la précision du champ |
| `date` | identique au caractère près (format donné dans la consigne de sortie) |
| `booleen` | `true` ou `false` identique |

Une valeur attendue `null` n'est juste qu'avec `null`. Un document est parfait quand tous ses champs
sont justes ; avec plusieurs enregistrements par document, les enregistrements sont appariés avant
la comparaison, et un enregistrement en trop rend le document imparfait.

## Mettre à jour le skill dans un projet

```bash
python3 <chemin du skill>/scripts/installer.py <dossier du projet> --mettre-a-jour
```

Les scripts, références et modèles sont remplacés ; le `SKILL.md` du projet, et donc sa section 4,
est gardé. La nouvelle version est posée à côté (`SKILL.nouveau.md`) pour comparaison.

## Évaluer le skill lui-même

`evals/evals.json` décrit les cas d'essai du skill, au format des Agent Skills. Le skill n'est
générique qu'une fois validé sur deux problèmes différents ; le second cas (plusieurs
enregistrements par document, autre format d'entrée) reste à constituer.

## Prérequis

- Python 3.12 et `uv` ;
- les scripts déclarent leur seule dépendance (PyYAML) dans leur en-tête : `uv run` l'installe.
