#!/bin/bash
# « Harnais » de preuve de la cage : lance la sonde (argument : chemin hôte du test caché).
exec python3 /opt/harnais/sonde.py "$@"
