# Utilities

Colours for `.qspec` files. Both tools read the same rules: `vscode/syntaxes/qspec.tmLanguage.json`.

| Path | Holds | Install |
|---|---|---|
| `vscode/` | Extension for VS Code and Cursor. Also colours code blocks marked `qspec` in Markdown | `vscode/install.sh` |
| `quicklook/` | Preview in Finder: select a `.qspec` file and press Space. macOS 12 or newer | `quicklook/build.sh install` |
| `test/` | Checks that both tools colour every `.qspec` file in the project the same way | |

## Changing the grammar

The Quick Look plugin understands only part of the TextMate format: `match`, `name`, `captures`, `patterns` and `include`.
QSpec is read line by line, so `begin` and `end` are not needed. Words from a new extension are coloured at the start
of a line; to colour them on indented lines too, add them to `extension-word`.

```sh
cd utils/test && npm install && npm test
```

Then install both tools again.

## Quick Look

Needs Xcode. `build.sh` signs with your first "Apple Development" certificate, or without one if there is none.
Set `SIGN_IDENTITY=-` to sign without one. If no preview shows up, turn on QLSpec in
System Settings › General › Login Items & Extensions › Quick Look.

To remove it:

```sh
pluginkit -r ~/Applications/QLSpec.app/Contents/PlugIns/SpecPreview.appex
rm -rf ~/Applications/QLSpec.app && qlmanage -r
```
