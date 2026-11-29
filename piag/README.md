# PIAG : mettre en place le banc sur un poste d'entreprise

Branche `PIAG` : le banc des harnais, préparé pour un poste d'entreprise sous WSL, où le modèle (Gemini 3.7 Flash) est servi par le portail IAG, compatible OpenAI, et où les documents sont un goldset de l'équipe.

| Fichier | Rôle |
|---|---|
| [AMORCAGE.md](AMORCAGE.md) | consigne à donner à un agent de code sur le poste : mise en place et vérifications, sans aucun essai (diagnostic du poste, portail, tests, données du goldset, API de test, branchement de chaque harnais, documentation mise à jour pour ce poste, bilan) |
| [identite.exemple](identite.exemple) | modèle de `identite.local` : identité git du poste (utilisateur, adresse, co-auteur des commits) |
| `identite.local`, `etat-du-poste.md` | remplis sur le poste, jamais versionnés |

## Mise en route sur le poste

La branche est récupérée en **archive**, sans le dossier `.git` : le poste n'emporte ni l'historique du dépôt ni l'identité de ses auteurs (nom et adresse inscrits dans chaque commit). Un dépôt git neuf est créé sur le poste, avec l'identité du poste.

```bash
curl -fL -o PIAG.tar.gz https://github.com/floSa/Harness-Test-Bench/archive/refs/heads/PIAG.tar.gz
tar -xzf PIAG.tar.gz && rm PIAG.tar.gz
mv Harness-Test-Bench-PIAG Harness-Test-Bench && cd Harness-Test-Bench
cp piag/identite.exemple piag/identite.local      # puis le remplir (valeurs entre guillemets)
. piag/identite.local
git init -b PIAG
git config user.name "$GIT_UTILISATEUR" && git config user.email "$GIT_EMAIL"
outils/installer-garde-fous.sh --poste-entreprise
git add -A && git commit -q -m "PIAG : état de départ" -m "Co-authored-by: $COAUTEUR"
git log --format='%an <%ae>' | sort -u           # seule l'identité du poste
```

Si `github.com` n'est pas joignable depuis WSL : ouvrir la branche `PIAG` sur GitHub dans le navigateur, « Code », « Download ZIP », copier l'archive dans WSL, `unzip`, puis reprendre à la troisième ligne.

Poste où la branche a déjà été clonée avec `git clone` : l'historique de ce clone garde l'identité des auteurs. Pour repartir d'un dépôt neuf sans perdre les fichiers : `rm -rf .git`, puis reprendre à `git init -b PIAG` ; les commits locaux déjà faits disparaissent (pas les fichiers, ni ce qui est hors git : `.env`, `goldset/`, import, résultats).

Copier ensuite le goldset dans `goldset/` à la racine (forme attendue : [banc-essai/documentation/goldset.md](../banc-essai/documentation/goldset.md)), puis donner à l'agent de code :

```text
Lis piag/AMORCAGE.md et exécute-le niveau par niveau, en t'arrêtant à chaque décision réservée.
```

À la fin, `piag/etat-du-poste.md` dit, point par point, ce qui est en place et vérifié ; le premier essai se lance ensuite à la main (commande donnée dans ce bilan).
