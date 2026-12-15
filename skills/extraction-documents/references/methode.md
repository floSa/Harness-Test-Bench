# Méthode

## Jeux de données

| Jeu | Où | Usage permis |
|---|---|---|
| Entraînement | `sortie/jeux/entrainement/` | tout : lire, comparer, régler |
| Validation | `sortie/jeux/validation/` | lire et comprendre les erreurs ; c'est elle qui désigne le meilleur essai |
| Test | `documents.test` de la configuration | une seule évaluation, à la fin ; jamais ouvert avant |

Les deux premiers dossiers sont des liens créés par `verifier_configuration.py`. Si la configuration
ne donne pas de validation, une part de l'entraînement est prélevée, toujours la même.

Le score en validation est optimiste : l'agent l'a regardée. Le score sur le test, jamais vu, est le
seul qui annonce le comportement sur des documents neufs.

## Premier essai

Le premier essai doit arriver tôt : un programme simple qui traite tous les documents, même mal,
vaut mieux qu'un programme parfait sur trois champs. Il fixe la référence et vérifie que la chaîne
complète fonctionne (lancement, JSON, notation).

## Choisir la correction suivante

1. Dans `erreurs.csv`, compter les erreurs par champ.
2. Pour le champ le plus faible, regarder les colonnes `attendu` et `obtenu` :
   - `(absent)` ou `null` à tort : la valeur n'est pas trouvée (lecture, emplacement) ;
   - bonne information sous une autre forme : la normalisation est en cause (unité, format, casse) ;
   - autre valeur : mauvais emplacement, ou piège du document (valeur corrigée, doublon, contradiction).
3. Ouvrir deux ou trois documents en échec avant de corriger.
4. Une correction par essai, pour savoir ce qui a fait monter ou baisser le score.

Une correction qui ne vaut que pour un document précis (identifiant, valeur recopiée) est interdite :
elle améliore la validation sans rien apprendre.

## Modèle d'IA

- Pendant la construction : seulement les modèles dont `construction` vaut `oui`, dans le budget.
- Dans le programme livré : seulement si `programme` vaut `oui`. Sinon, `evaluer.py` retire les clés
  de l'environnement du programme : un appel au modèle y échoue.
- Le coût par document du programme livré compte dans le rapport.

## Données

- Si `interdit.donnees_hors_poste` vaut `oui`, aucun document ni extrait de document n'est envoyé à un
  service externe : ni modèle distant, ni service d'OCR en ligne.
- Les référentiels servent à normaliser (codes, listes de valeurs) ; ils ne remplacent pas la lecture.
