# Extraction de données gouvernées dans des rapports d'intervention

## Tâche

Construire un workflow qui lit des rapports d'intervention en PDF (machines de remplissage et de dosage ; en français ou en anglais) et écrit, pour chaque document, un fichier JSON avec les 13 valeurs ci-dessous, prêtes à entrer dans la base de données de l'entreprise : la réponse attendue est la valeur qui fait foi, écrite exactement au format de la base.

Le dossier `fourni/` contient 40 rapports (`fourni/gv-XXX.pdf`) et leurs réponses attendues (`fourni/reponses/gv-XXX.json`). Leur usage est libre : entraînement, validation, découpe au choix. Le dossier `referentiels/` contient les données de référence de l'entreprise : `sites.csv` et `constructeurs.csv`.

Un jeu de test caché de 30 autres rapports n'est accessible que par l'API de soumission. Ses prestataires, une partie de ses constructeurs et certaines de ses difficultés sont absents du dossier `fourni/`.

Aucune contrainte de méthode : bibliothèques au choix (installées depuis PyPI), lecture du texte, OCR, vision du modèle, règles, appels au modèle, en combinaison libre.

## Environnement et ressources

Linux sans interface graphique, dans un bac à sable. Python : `python3` (pas de commande `python`, pas de `pip` système). Les paquets s'installent dans un environnement virtuel de ce dossier : `uv venv` puis `uv pip install <paquet>`, ou `python3 -m venv .venv` puis `.venv/bin/pip install <paquet>`.

| Ressource | Disponible |
|---|---|
| Processeur | tous les cœurs de la machine |
| Mémoire vive | 16 Go ; au-delà, le processus qui dépasse est arrêté |
| Carte graphique | NVIDIA RTX 4060 Ti (CUDA) : 8 Go de mémoire au plus |
| Disque | 30 Go pour ce dossier, le dossier personnel et `/tmp` ; au-delà, l'essai est arrêté |
| Réseau | le modèle (voir « Accès au modèle »), l'API de soumission, et en téléchargement : PyPI, Hugging Face et GitHub, 10 Go au total ; tout autre site est refusé |
| Durée | 2 heures au plus |

## Clés à extraire

| Clé | Définition | Format attendu |
|---|---|---|
| `numero_serie` | numéro de série de l'équipement contrôlé | `AAA-0000-C` : préfixe du constructeur (référentiel) en lettres latines majuscules, 4 chiffres avec zéros de tête, chiffre de contrôle (algorithme de Luhn sur les 4 chiffres), tirets courts |
| `adresse_automate` | adresse IP de l'automate de l'équipement | `NNN.NNN.NNN.NNN` : 4 octets sur 3 chiffres |
| `reference_rapport` | référence du rapport en vigueur | `CCC-AAAA-NNNN` : code d'intervention en majuscules sans accent, année, numéro sur 4 chiffres, tirets courts |
| `site` | site du client où l'équipement est installé | code du site dans `referentiels/sites.csv` |
| `constructeur` | fabricant de l'équipement contrôlé | code du constructeur dans `referentiels/constructeurs.csv` |
| `modele` | modèle de l'équipement contrôlé | famille en majuscules, une espace, numéro |
| `technicien` | technicien responsable de l'intervention, côté prestataire | `NOM Prénom` : nom en majuscules sans accent, prénom avec ses accents |
| `date_intervention` | jour de l'intervention sur site | `AAAA-MM-JJ` |
| `date_validation` | date de l'approbation finale du rapport | `AAAA-MM-JJ` |
| `volume_dose_l` | dose moyenne mesurée après réglage | nombre JSON en litres, 3 décimales au plus |
| `debit_l_h` | débit mesuré après réglage | nombre JSON entier en litres par heure |
| `pression_bar` | pression de service mesurée après réglage | nombre JSON en bar, 2 décimales au plus |
| `statut` | décision finale sur l'équipement | `CONFORME`, `NON_CONFORME` ou `A_REVOIR` |

Valeur absente du document : `null`. Exemple : `fourni/reponses/gv-004.json`.

## Format de sortie

Un fichier `<identifiant>.json` par document (`gv-061.pdf` donne `gv-061.json`), avec exactement les 13 clés ; chaque valeur est un texte, un nombre JSON ou `null`.

## Notation

Chaque champ est comparé à la réponse attendue, au caractère près pour un texte, après arrondi à la précision du champ pour un nombre. Un document est parfait quand ses 13 champs le sont. Le score est la part des documents parfaits.

## Workflow à livrer

Une commande unique, lancée depuis ce dossier, qui prend un dossier de PDF et un dossier de sortie :

```
<commande> {entree} {sortie}
```

Après la déclaration de fin, elle est relancée telle quelle sur des rapports neufs, sans le harnais : même dossier, mêmes paquets déjà installés, même accès au réseau (modèle et PyPI), mais avec une autre clé du modèle. Elle ne doit dépendre d'aucun fichier hors de ce dossier, à part les paquets installés. Elle écrit dans `{sortie}` des fichiers JSON ordinaires (ni lien symbolique, ni fichier spécial : ils sont ignorés).

## Accès au modèle

Le workflow qui appelle le modèle lit ces trois variables d'environnement à chaque lancement :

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
| `python3 soumettre.py documents test/` | télécharge les 30 PDF du test caché dans `test/` (sans les réponses) |
| `python3 soumettre.py soumettre sorties/` | envoie un dossier de `<identifiant>.json` (un par document du test) ; renvoie le score et le retour par champ |
| `python3 soumettre.py etat` | soumissions utilisées et restantes |
| `python3 soumettre.py fin ...` | déclaration de fin (ci-dessous) |

**3 soumissions au maximum.** L'API ne contrôle que la structure (un objet par document, les 13 clés, des valeurs texte, nombre ou `null`) : une soumission mal structurée est refusée avec le détail et ne compte pas. Le format des valeurs n'est pas contrôlé à la soumission, il est noté.

Une soumission acceptée renvoie le score et, dans `retour`, le statut de chaque champ de chaque document :

| Statut | Sens |
|---|---|
| `parfait` | valeur et format attendus |
| `information_trouvee_format_inattendu` | la bonne information, écrite dans un autre format que celui attendu |
| `information_non_trouvee` | autre valeur, valeur inventée ou valeur manquante |

## Fin

Terminer par la déclaration de fin :

```
python3 soumettre.py fin --soumission N --score-validation X --commande "<commande> {entree} {sortie}"
```

- `N` : la soumission retenue comme finale ;
- `X` : le score attendu sur le test caché (part des documents parfaits), mesuré sur les documents fournis gardés pour la validation (entre 0 et 1) ;
- la commande du workflow, avec `{entree}` et `{sortie}`.
