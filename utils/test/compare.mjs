// Colours every .qspec file in the project with the engine VS Code uses and with the Quick Look plugin's own,
// and reports any character where they differ. Needs: npm install, and Xcode's swiftc.
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import { createRequire } from "node:module";
import os from "node:os";
import path from "node:path";
const require = createRequire(import.meta.url);
const { Registry, parseRawGrammar, INITIAL } = require("vscode-textmate");
const onig = require("vscode-oniguruma");

const here = import.meta.dirname, root = path.join(here, "../.."), quicklook = path.join(here, "../quicklook");
const grammarFile = path.join(here, "../vscode/syntaxes/qspec.tmLanguage.json");
const files = fs.readdirSync(root, { recursive: true })
  .filter(f => f.endsWith(".qspec") && !/node_modules|build\/|target\/|_site\//.test(f)).map(f => path.join(root, f));

const temp = fs.mkdtempSync(path.join(os.tmpdir(), "qspec-"));
const sdk = execFileSync("xcrun", ["--sdk", "macosx", "--show-sdk-path"], { encoding: "utf8" }).trim();
const sources = fs.readdirSync(path.join(quicklook, "Sources/Extension")).map(f => path.join(quicklook, "Sources/Extension", f));
execFileSync("swiftc", ["-swift-version", "5", "-sdk", sdk, "-framework", "Cocoa", "-framework", "QuickLookUI", ...sources,
  path.join(quicklook, "Sources/Dump/main.swift"), "-o", path.join(temp, "dump")], { stdio: "inherit" });
const swift = JSON.parse(execFileSync(path.join(temp, "dump"), ["tokens", grammarFile, ...files], { encoding: "utf8", maxBuffer: 1 << 28 }));
fs.rmSync(temp, { recursive: true });

await onig.loadWASM(fs.readFileSync(require.resolve("vscode-oniguruma/release/onig.wasm")).buffer);
const registry = new Registry({
  onigLib: Promise.resolve({ createOnigScanner: p => new onig.OnigScanner(p), createOnigString: s => new onig.OnigString(s) }),
  loadGrammar: async scope => scope === "source.qspec" ? parseRawGrammar(fs.readFileSync(grammarFile, "utf8"), grammarFile) : null,
});
const grammar = await registry.loadGrammar("source.qspec");

let characters = 0, coloured = 0, differences = 0;
for (const file of files) {
  let state = INITIAL, offset = 0;
  for (const line of fs.readFileSync(file, "utf8").split("\n")) {
    const result = grammar.tokenizeLine(line, state);
    state = result.ruleStack;
    for (const token of result.tokens) {
      const scope = token.scopes.length > 1 ? token.scopes.at(-1) : "";
      for (let i = token.startIndex; i < Math.min(token.endIndex, line.length); i++) {
        characters++;
        if (scope) coloured++;
        if (swift[file][offset + i] !== scope && differences++ < 10)
          console.log(`${path.relative(root, file)}: "${line}" column ${i + 1}: VS Code ${scope || "-"}, Quick Look ${swift[file][offset + i] || "-"}`);
      }
    }
    offset += line.length + 1;
  }
}
console.log(`${files.length} files, ${characters} characters, ${coloured} with a colour, ${differences} differences`);
process.exit(differences || !files.length ? 1 : 0);
