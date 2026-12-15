# Structure du dossier de sortie

Tout ce que l'agent écrit va dans le dossier `sortie` de la configuration (par défaut `sortie/`).
Rien n'est écrit ailleurs dans le projet.

```
sortie/
├── programme/                le livrable, et lui seul (dépôt git, un commit par essai)
│   ├── README.md             installation, commande, ressources, performances, limites
│   ├── extraire.py           la commande : uv run extraire.py <entree> <sortie>
│   ├── extraction/           le code appelé par extraire.py
│   ├── tests/                tests du programme (facultatif)
│   ├── pyproject.toml        dépendances (uv add)
│   └── uv.lock               versions figées
├── jeux/
│   ├── entrainement/         liens vers les documents d'entraînement
│   └── validation/           liens vers les documents de validation
├── essais/
│   └── essai-01/
│       ├── score.json        score principal et détail par champ
│       ├── erreurs.csv       une ligne par champ faux : document ; enregistrement ; champ ; attendu ; obtenu
│       ├── note.md           changement, version de la recette, commit du programme
│       └── predictions/      JSON produits
├── recettes/                 une copie de chaque version de SKILL.md utilisée
├── journal.md                une ligne par essai
├── etat.json                 tenu par les scripts : départ, dépense de départ, essais, test
├── resultat-test.json        évaluation finale sur le test
└── rapport.md                score final, déroulé, erreurs restantes, écarts
```

| Fichier | Écrit par | Quand |
|---|---|---|
| `programme/` | l'agent | à chaque essai |
| `programme/README.md` | l'agent | à chaque nouveau meilleur essai, et à la livraison |
| `jeux/`, `etat.json` | `verifier_configuration.py` | au premier passage valide |
| `essais/`, `journal.md`, `recettes/` | `evaluer.py` | à chaque essai |
| `resultat-test.json` | `evaluer.py --jeu test` | une fois, à la fin |
| `rapport.md` | l'agent | à la livraison |

`etat.json`, `journal.md` et `essais/` ne se modifient jamais à la main : ils permettent de reprendre
une session et de retrouver quelle recette a produit quel score.
