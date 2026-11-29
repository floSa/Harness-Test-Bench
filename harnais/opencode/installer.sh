#!/usr/bin/env bash
# Installe OpenCode (version figée, binaire officiel de GitHub ou de son miroir BANC_MIROIR_GITHUB,
# empreinte SHA-256 vérifiée) dans harnais/opencode/installe/ (hors git), avec ripgrep, que les
# outils glob et grep d'OpenCode utilisent : posé d'avance, OpenCode ne le télécharge pas depuis
# GitHub dans la cage (où GitHub est refusé). Aucun droit administrateur, rien hors de ce dossier.
#
#   harnais/opencode/installer.sh
set -euo pipefail
cd "$(dirname "$0")"
VERSION=1.19.6
ARCHIVE=opencode-linux-x64.tar.gz
SHA256=47734e08968b30cc22a0bffb6d9feeed76ad4aa743213a12122040392d09a057
# ripgrep : version et archive que télécharge OpenCode 1.19.6 (packages/core/src/ripgrep/binary.ts)
RG_VERSION=15.1.0
RG_ARCHIVE=ripgrep-$RG_VERSION-x86_64-unknown-linux-musl.tar.gz
RG_SHA256=1c9297be4a084eea7ecaedf93eb03d058d6faae29bbc57ecdaf5063921491599
GITHUB=${BANC_MIROIR_GITHUB:-https://github.com}
URL="${GITHUB%/}/anomalyco/opencode/releases/download/v$VERSION/$ARCHIVE"
RG_URL="${GITHUB%/}/BurntSushi/ripgrep/releases/download/$RG_VERSION/$RG_ARCHIVE"
if [ -x installe/opencode ] && [ "$(installe/opencode --version 2>/dev/null)" = "$VERSION" ]; then
  echo "OpenCode $VERSION déjà installé"
else
  rm -rf installe && mkdir -p installe
  curl -fsSL -o "installe/$ARCHIVE" "$URL"
  echo "$SHA256  installe/$ARCHIVE" | sha256sum -c --quiet
  tar -xzf "installe/$ARCHIVE" -C installe
  rm "installe/$ARCHIVE"
  echo "OpenCode $(installe/opencode --version) installé dans harnais/opencode/installe/"
fi
if [ -x installe/rg ] && installe/rg --version | head -1 | grep -q "ripgrep $RG_VERSION"; then
  echo "ripgrep $RG_VERSION déjà installé"
else
  curl -fsSL -o "installe/$RG_ARCHIVE" "$RG_URL"
  echo "$RG_SHA256  installe/$RG_ARCHIVE" | sha256sum -c --quiet
  tar -xzf "installe/$RG_ARCHIVE" -C installe --strip-components=1 "${RG_ARCHIVE%.tar.gz}/rg"
  rm "installe/$RG_ARCHIVE"
  echo "$(installe/rg --version | head -1) installé dans harnais/opencode/installe/"
fi
