# QSpec for VS Code

Colours `.qspec` files, and code blocks marked `qspec` in Markdown. Also folding by indentation, comment toggling and bracket pairs.

```sh
./install.sh                      # packages the extension and installs it in VS Code
EDITOR_CLI=cursor ./install.sh    # the same for Cursor

code --uninstall-extension local.qspec      # or: cursor --uninstall-extension local.qspec
```

Needs Node and the editor's command, `code` or `cursor`. The first run downloads `vsce`, the VS Code packaging tool.
