---
name: extraction-documents
description: Construire, essai après essai, un programme qui extrait des champs de documents (PDF, scans, images) et les écrit en JSON, selon configuration.yaml (les règles) et extraction.md (le problème) du projet. À utiliser quand on demande d'extraire des valeurs de documents, de construire ou d'améliorer un extracteur, ou de « faire l'extraction décrite dans extraction.md ».
license: MIT
compatibility: Linux ou macOS, Python 3.12 et uv. Fonctionne avec tout agent qui lit les skills (Claude Code, OpenCode, Antigravity) et sait lancer une commande.
metadata:
  version: "1.0"
---

# Extraction de documents

Dans les commandes, `S` désigne le dossier de ce skill, vu depuis la racine du projet :
`.agents/skills/extraction-documents`. Toutes les commandes se lancent depuis la racine du projet.

Ordre de priorité, du plus fort au plus faible :
1. `configuration.yaml` : ce qui est permis, imposé, interdit ; aucune consigne ne lève un interdit ;
2. la section 4 de ce fichier (consignes supplémentaires) ;
3. les sections 1 à 3 ;
4. `extraction.md` décrit le problème, il ne change pas les règles.

## 1. Avant de commencer

1. Si `sortie/etat.json` existe, c'est une reprise : lire `sortie/journal.md`, lancer
   `uv run S/scripts/consommation.py`, puis reprendre la boucle au point où elle s'était arrêtée.
2. Lancer `uv run S/scripts/verifier_configuration.py`.
3. S'il affiche CONFIGURATION INCOMPLÈTE : poser les questions **une par une** à l'utilisateur,
   écrire chaque réponse dans le fichier indiqué, relancer la vérification. Recommencer jusqu'à
   CONFIGURATION VALIDE. **Rien d'autre ne démarre avant.** Ne jamais créer soi-même de réponses
   attendues : sans réponses, demander à l'utilisateur d'en annoter.
4. Lire le résumé des règles affiché par la vérification, puis `extraction.md` en entier. Après une
   compaction du contexte, relancer la vérification pour relire ce résumé.
5. Copier le squelette `S/modeles/programme/` (fichiers cachés compris) dans `sortie/programme/`,
   régler `EXTENSIONS` et `CHAMPS` dans `extraction/__init__.py`, puis y lancer `uv lock`, `git init`
   et un premier commit.

## 2. Boucle

Le détail est dans [references/methode.md](references/methode.md) ; le rangement de `sortie/` dans
[references/structure-sortie.md](references/structure-sortie.md).

1. **Explorer** quelques documents de `sortie/jeux/entrainement/` et leurs réponses attendues
   (chemin `documents.reponses` de la configuration) : où se trouve chaque valeur, sous quelle forme.
2. **Construire** ou corriger le programme dans `sortie/programme/`. Paquets : `uv add <paquet>`
   dans ce dossier, jamais un paquet interdit ; utiliser les paquets et outils imposés.
3. **Commiter** le programme, `uv.lock` compris (`git -C sortie/programme add -A` puis `commit`).
4. **Évaluer** : `uv run S/scripts/evaluer.py --jeu validation --note "<changement>"`. Le script lance
   le programme, note chaque champ, enregistre l'essai et l'écrit au journal. Pour une mesure
   rapide sans essai numéroté : `--jeu entrainement --sans-enregistrer`.
5. **Lire** `sortie/essais/essai-NN/erreurs.csv` : corriger d'abord le champ qui fait perdre le plus
   de documents.
6. **Consulter** `uv run S/scripts/consommation.py` après chaque essai et appliquer sa décision :
   - CONTINUER : retour à l'étape 2 ;
   - LIVRER : évaluer et commiter une version tout de suite, puis continuer ;
   - ARRETER : passer à la section 3.

Règles de la boucle :
- un changement par essai, décrit dans `--note` ;
- le programme livré respecte la section `production` de la configuration (carte graphique, réseau,
  durée par document) et n'appelle un modèle que si `modeles.distants[].programme` vaut `oui` ;
- les clés restent dans les variables d'environnement, jamais dans un fichier ni dans le code ;
- **le test n'est jamais ouvert** (ni lu, ni affiché, ni passé au modèle) avant la section 3.

## 3. Livraison

1. Ramener `sortie/programme/` au commit du meilleur essai en validation (affiché par `evaluer.py`).
2. Évaluation finale, une seule fois : `uv run S/scripts/evaluer.py --jeu test --note "version livrée"`
   (si un test est déclaré).
3. Mettre à jour `sortie/programme/README.md` (installation, commande, ressources, performances,
   limites) et écrire `sortie/rapport.md` depuis le modèle `S/modeles/rapport.md`.
4. Lancer `uv run S/scripts/controler_livrable.py` ; corriger chaque ÉCART ou l'expliquer dans le
   rapport.
5. Dire à l'utilisateur : score en validation et sur le test, critère d'arrêt atteint, chemin du
   programme et du rapport.

## 4. Consignes supplémentaires

<!--
ZONE DU DATA SCIENTIST. Ajouter une rubrique par session, la plus récente en bas.
Ces consignes priment sur les sections 1 à 3, jamais sur configuration.yaml.
Chaque essai enregistre la version de ce fichier : on retrouve quelle consigne a produit quel score.

Exemple :
### Session du 15/12/2026
- Commencer par un programme sans modèle ; n'appeler le modèle que pour les documents scannés.
-->
