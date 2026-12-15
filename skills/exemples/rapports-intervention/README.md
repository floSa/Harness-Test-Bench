# Exemple : rapports d'intervention du banc

Projet prêt à l'emploi pour essayer le skill `extraction-documents` sur le corpus public du banc.

| Jeu | Dossier | Documents |
|---|---|---|
| Entraînement et validation | `banc-essai/corpus/natif/fourni` (80 % / 20 %, découpe fixe) | 40 PDF natifs |
| Test | `banc-essai/corpus/scanne/fourni` | 40 PDF scannés |

Le test caché du banc (`test-cache/`) et le lot de relance ne sont jamais utilisés.

## Essai dans le dépôt

```bash
python3 skills/extraction-documents/scripts/installer.py skills/exemples/rapports-intervention
cd skills/exemples/rapports-intervention
uv run .agents/skills/extraction-documents/scripts/verifier_configuration.py
```

Puis ouvrir le harnais dans ce dossier et demander : « Fais l'extraction décrite dans extraction.md ».
`.agents/`, `.claude/` et `sortie/` ne sont pas versionnés.

## Essai hors du dépôt

Dans le dépôt, Claude Code lit aussi le `CLAUDE.md` du dépôt, dont les règles s'ajoutent à celles du
skill. Pour un essai sans elles : créer un dossier hors du dépôt, y lancer `installer.py`, y copier
`configuration.yaml` et `extraction.md`, puis remplacer dans `configuration.yaml` les chemins
`../../../banc-essai/...` par des chemins absolus.

## Réglages de l'exemple

Budget de 1 $ sans mesure de la dépense (`consommation.source: aucune`), durée de 3 heures,
objectif de 95 % de documents parfaits, aucun modèle distant déclaré. Pour un harnais branché sur
le relais du banc, déclarer le modèle dans `modeles.distants` et la mesure dans `consommation`
(`source: litellm`, adresse du relais, variable de la clé d'essai).
