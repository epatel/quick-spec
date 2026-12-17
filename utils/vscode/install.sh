#!/bin/bash
# Package the extension and install it in VS Code, or in the editor named by EDITOR_CLI, such as cursor.
# Extra arguments go to the editor's command.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build
npx --yes @vscode/vsce package --allow-missing-repository --skip-license --out build/qspec.vsix
"${EDITOR_CLI:-code}" --install-extension build/qspec.vsix --force "$@"
