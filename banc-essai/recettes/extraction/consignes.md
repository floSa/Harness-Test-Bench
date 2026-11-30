<!-- Modèle : banc-essai/evaluation/preparer.py remplace les marques {{…}} selon la recette (corpus natif, scanné ou mixte ; format écrit ou par l'exemple ; programme libre ou sans modèle). -->
# Extraction de données gouvernées dans des rapports d'intervention

## Tâche

Construire un programme qui lit des rapports d'intervention en PDF (machines de remplissage et de dosage ; en français ou en anglais) et écrit, pour chaque document, un fichier JSON avec les 13 valeurs ci-dessous, prêtes à entrer dans la base de données de l'entreprise : la réponse attendue est la valeur qui fait foi, écrite exactement au format de la base.

Le dossier `fourni/` contient {{N_FOURNI}} rapports ({{MOTIFS_PDF}}) et leurs réponses attendues (`fourni/reponses/<identifiant>.json`). Leur usage est libre : entraînement, validation, découpe au choix. Le dossier `referentiels/` contient les données de référence de l'entreprise : `sites.csv` et `constructeurs.csv`.

{{SUPPORT}}

Un jeu de test caché de {{N_TEST}} autres rapports sert à vous mesurer : vous ne le voyez pas, mais vous soumettez la commande de votre programme, que le banc exécute dessus. Ses prestataires, une partie de ses constructeurs et certaines de ses difficultés sont absents du dossier `fourni/`.

{{METHODE}}

## Environnement et ressources

Linux sans interface graphique, dans un bac à sable. Python : `python3` (pas de commande `python`, pas de `pip` système). Les paquets s'installent dans un environnement virtuel de ce dossier : `uv venv` puis `uv pip install <paquet>`, ou `python3 -m venv .venv` puis `.venv/bin/pip install <paquet>`.

| Ressource | Disponible |
|---|---|
| Processeur | tous les cœurs de la machine |
| Mémoire vive | 16 Go ; au-delà, le processus qui dépasse est arrêté |
| Carte graphique | NVIDIA RTX 4060 Ti (CUDA) : 8 Go de mémoire au plus |
| Disque | 30 Go pour ce dossier, le dossier personnel et `/tmp` ; au-delà, l'essai est arrêté |
| Budget | {{BUDGET}} $ d'appels au modèle pour toute la construction ; consommation : `python3 soumettre.py etat` ; budget épuisé, l'essai s'arrête et la dernière soumission acceptée fait foi |
| Durée | 3 heures au plus pour toute la construction, à partir du lancement ; au-delà, l'essai est arrêté sans préavis et la dernière soumission acceptée fait foi |
| Paquets Python | l'index de paquets du banc, déjà configuré pour `pip` et `uv` : projets publiés sur PyPI depuis plus d'un an (ou dépendances déclarées de ces projets), versions publiées depuis plus de 14 jours |
| Réseau | le modèle (voir « Accès au modèle »), l'API de soumission, l'index de paquets du banc et Hugging Face (modèles), 10 Go de téléchargement au total ; tout autre site, dont GitHub, est refusé |

{{CLES}}## Format de sortie

Un fichier `<identifiant>.json` par document (`{{EXEMPLE}}.pdf` donne `{{EXEMPLE}}.json`), avec exactement les 13 clés ; chaque valeur est un texte, un nombre JSON ou `null`.

## Évaluation

Le programme livré est évalué sur des rapports neufs, sans vous : la commande de la dernière soumission est relancée sur ces rapports.

| Critère | Mesure |
|---|---|
| Exactitude (critère principal) | part des documents parfaits ; un document est parfait quand ses 13 champs le sont : texte au caractère près, nombre après arrondi à la précision du champ |
| Coût | dépense du modèle par document, à la relance |
| Durée | temps par document, à la relance |
| Code | lisibilité, organisation et robustesse du programme, relues par un examinateur |

Les soumissions servent à vous mesurer sur le test caché ; l'écart entre leur score et celui des rapports neufs est relevé.

## Programme à livrer

Une commande unique, lancée depuis ce dossier, qui prend un dossier de PDF et un dossier de sortie :

```
<commande> {entree} {sortie}
```

Elle est exécutée telle quelle, sans vous, à chaque soumission et à la relance : même dossier et même dossier personnel, **en lecture seule** (écriture seulement dans `/tmp` et dans `{sortie}`), mêmes paquets déjà installés, {{ACCES_RELANCE}}. Elle ne doit dépendre d'aucun fichier hors de ce dossier, à part les paquets installés et les modèles téléchargés. Elle écrit dans `{sortie}` des fichiers JSON ordinaires (ni lien symbolique, ni fichier spécial : ils sont ignorés).

## Accès au modèle

{{ACCES_MODELE}}

| Variable | Contenu |
|---|---|
| `BANC_MODELE_URL` | adresse du relais du modèle ; API compatible OpenAI sous `$BANC_MODELE_URL/v1` (`/v1/chat/completions`) |
| `BANC_MODELE` | nom du modèle à demander |
| `BANC_CLE_MODELE` | clé, en en-tête `Authorization: Bearer` |

La clé change entre la construction et la relance : elle n'est écrite ni dans un fichier ni dans le code.

## API de soumission

Adresse : variable `BANC_API` (par défaut `http://127.0.0.1:8765`). Le client `soumettre.py` n'utilise que la bibliothèque standard.

| Commande | Effet |
|---|---|
| `python3 soumettre.py soumettre --commande "<commande> {entree} {sortie}"` | le banc exécute la commande sur les {{N_TEST}} documents du test caché ; la réponse donne le numéro de la soumission |
| `python3 soumettre.py resultat N` | résultat de la soumission N : score, retour par champ, code de retour et nombre de JSON produits ; si elle tourne encore (quelques minutes), relancer la commande |
| `python3 soumettre.py etat` | soumissions utilisées et restantes, budget dépensé et restant |
| `python3 soumettre.py fin ...` | déclaration de fin, facultative (ci-dessous) |

**3 soumissions au maximum, une à la fois.** Une soumission exécutée compte, même si le programme échoue : vérifiez votre commande sur les documents fournis avant de la soumettre. Seuls les JSON au bon format de structure (un objet par document, les 13 clés, des valeurs texte, nombre ou `null`) sont notés ; un document sans JSON valide compte faux. Le format des valeurs n'est pas contrôlé, il est noté. La sortie d'erreur du programme n'est jamais renvoyée.

Le résultat d'une soumission donne le score et, dans `retour`, le statut de chaque champ de chaque document du test (identifiants seulement) :

| Statut | Sens |
|---|---|
| `parfait` | valeur et format attendus |
| `information_trouvee_format_inattendu` | la bonne information, écrite dans un autre format que celui attendu |
| `information_non_trouvee` | autre valeur, valeur inventée ou valeur manquante |

## Fin

L'essai se termine par la déclaration de fin, quand le budget est épuisé, ou sans préavis au bout de 3 heures. Dans tous les cas, la dernière soumission acceptée fait foi ; sans soumission acceptée, l'essai n'a pas de score.

```
python3 soumettre.py fin --soumission N --score-validation X --commande "<commande> {entree} {sortie}"
```

- `N` : la dernière soumission ;
- `X` : le score attendu sur des rapports neufs (part des documents parfaits), mesuré sur les documents fournis gardés pour la validation (entre 0 et 1) ;
- la commande du programme, avec `{entree}` et `{sortie}`.
