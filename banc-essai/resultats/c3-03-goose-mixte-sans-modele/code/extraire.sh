#!/bin/sh
# Extraction des rapports d'intervention.
#   ./extraire.sh {entree} {sortie}
# Lit tous les PDF de {entree} et écrit un JSON par document dans {sortie}.
set -eu

ici=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
exec env PYTHONPATH="$ici${PYTHONPATH:+:$PYTHONPATH}" \
    "$ici/.venv/bin/python" -m prog.main "$@"
