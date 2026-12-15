# Problème d'extraction

<!--
CE QU'ON CHERCHE. Remplir les quatre sections ; les commentaires comme celui-ci sont ignorés.
Les exemples sont dans les documents d'entraînement et leurs réponses attendues : ce fichier ne
donne que ce qu'ils ne disent pas (le sens des champs, le format voulu, l'aide du métier).
-->

## Contexte

<!-- Deux ou trois phrases : quels documents, dans quelles langues, à quoi servent les valeurs. -->

## Réglages

- enregistrements : un par document

<!--
enregistrements : « un par document » (réponse attendue = un objet JSON)
                  ou « plusieurs par document » (réponse attendue = une liste d'objets, par exemple
                  une ligne par article d'une facture).
-->

## Consignes générales

<!-- Consignes qui touchent plusieurs champs. Exemple :
- Une valeur barrée et corrigée à la main : prendre la correction.
-->

## Champs

<!--
Une ligne par champ ; nom = clé du JSON attendu.
type : texte (comparé au caractère près), texte_souple (sans tenir compte des majuscules, des
       accents ni des espaces), nombre, date, booleen.
précision : nombre de décimales comparées, pour un nombre (vide : valeur exacte).
critique : oui si une erreur sur ce champ rend le document inutilisable.
consigne de sortie : format, unité ou liste de valeurs permises (obligatoire).
où le trouver : aide du métier pour trouver la valeur (facultatif).
Valeur absente du document : null.
-->

| nom | définition | type | précision | critique | consigne de sortie | où le trouver |
|---|---|---|---|---|---|---|
| exemple_volume | dose moyenne mesurée après réglage | nombre | 1 | oui | en mL | tableau des essais, souvent écrit en cL |
