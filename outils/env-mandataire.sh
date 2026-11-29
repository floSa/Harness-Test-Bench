# À charger avant d'installer un harnais sur un poste d'entreprise (mandataire et certificat) :
#
#   . outils/env-mandataire.sh
#   harnais/<harnais>/installer.sh
#
# Lit dans .env (racine du dépôt) BANC_MANDATAIRE, BANC_SANS_MANDATAIRE, BANC_CERTIFICAT et les
# miroirs (BANC_MIROIR_PYPI, _NPM, _NODE, _GITHUB), et exporte les variables que respectent curl,
# npm, Node, pip, uv et les installateurs des harnais. Le relais et la cage lisent déjà .env
# eux-mêmes : ce fichier ne sert qu'aux installations faites depuis le terminal. Aucune valeur
# n'est affichée.
_racine="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
_lire() { grep -m1 "^$1=" "$_racine/.env" 2>/dev/null | cut -d= -f2- | sed -e 's/^["'\'']//' -e 's/["'\'']$//'; }
_m=$(_lire BANC_MANDATAIRE)
if [ -n "$_m" ]; then
  export HTTPS_PROXY="$_m" HTTP_PROXY="$_m" https_proxy="$_m" http_proxy="$_m"
  _d=$(_lire BANC_SANS_MANDATAIRE)
  export NO_PROXY="localhost,127.0.0.1${_d:+,$_d}" no_proxy="localhost,127.0.0.1${_d:+,$_d}"
fi
_c=$(_lire BANC_CERTIFICAT)
if [ -n "$_c" ]; then
  # fichier PEM complet (autorités publiques et interne) : voir banc-essai/documentation/modele-et-fournisseur.md
  export SSL_CERT_FILE="$_c" CURL_CA_BUNDLE="$_c" REQUESTS_CA_BUNDLE="$_c" PIP_CERT="$_c" NODE_EXTRA_CA_CERTS="$_c"
  export npm_config_cafile="$_c"
fi
_p=$(_lire BANC_MIROIR_PYPI)
[ -n "$_p" ] && export UV_DEFAULT_INDEX="$_p" PIP_INDEX_URL="$_p"
_n=$(_lire BANC_MIROIR_NPM)
[ -n "$_n" ] && export npm_config_registry="$_n"
_v=$(_lire BANC_MIROIR_NODE)
[ -n "$_v" ] && export BANC_MIROIR_NODE="$_v"
_g=$(_lire BANC_MIROIR_GITHUB)
[ -n "$_g" ] && export BANC_MIROIR_GITHUB="$_g"
_dit() { [ -n "$1" ] && echo défini || echo aucun; }
echo "mandataire : $(_dit "$_m") ; certificat : $(_dit "$_c") ; miroirs PyPI : $(_dit "$_p"), npm : $(_dit "$_n"), Node : $(_dit "$_v"), GitHub : $(_dit "$_g")"
unset _racine _m _c _d _p _n _v _g
unset -f _dit
unset -f _lire
