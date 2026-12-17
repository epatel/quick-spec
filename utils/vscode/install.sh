#!/bin/bash
# Package the extension and install it in VS Code. Extra arguments go to "code".
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build
npx --yes @vscode/vsce package --allow-missing-repository --skip-license --out build/qspec.vsix
code --install-extension build/qspec.vsix --force "$@"
