#!/usr/bin/env python3
"""Draw the state machines of QSpec files (the words of ext/states) as diagrams in an HTML page.

    qspec-states.py examples/board/board.qspec -o board-states.html
    qspec-states.py --mermaid examples/board/board.qspec

Things named in a `states` line may be declared in the file itself or in any file it uses.
The page loads Mermaid from a CDN to draw the diagrams; the rest of the page works offline.
"""
import argparse
import html
import os
import re
import sys
from collections import deque


def strip_comment(line):
    """Drop a # comment, but not a # inside quotes."""
    quoted = False
    for i, c in enumerate(line):
        if c == '"':
            quoted = not quoted
        elif c == "#" and not quoted:
            return line[:i].rstrip()
    return line.rstrip()


def split_data(text):
    """The pieces of an argument list, at commas outside quotes."""
    pieces, depth, quoted, start = [], 0, False, 0
    for i, c in enumerate(text):
        if c == '"':
            quoted = not quoted
        elif not quoted and c in "([":
            depth += 1
        elif not quoted and c in ")]":
            depth -= 1
        elif not quoted and depth == 0 and c == ",":
            pieces.append(text[start:i].strip())
            start = i + 1
    last = text[start:].strip()
    return pieces + [last] if last else pieces


def name_of(piece):
    return piece.split(":")[0].strip()


class Spec:
    def __init__(self):
        self.things = {}    # name -> {"fields": {field: (choices, default)}, "rules": [text], "file": path}
        self.machines = []  # {"thing", "field", "moves": [(from, to, by, data, line)], "file", "line", "unknown": [...]}
        self.dos = {}       # name -> [argument names], for every do

        self.read = set()

    def load(self, path):
        path = os.path.normpath(path)
        if path in self.read:
            return
        self.read.add(path)
        with open(path, encoding="utf-8") as f:
            lines = [strip_comment(l) for l in f]
        block, current = None, None
        for number, line in enumerate(lines, 1):
            if not line.strip():
                continue
            if not line[0].isspace():
                block, current = None, None
                words = line.split()
                if words[0] == "use" and len(words) > 1:
                    used = os.path.join(os.path.dirname(path), words[1] + ".qspec")
                    if os.path.exists(used):
                        self.load(used)
                elif words[0] == "thing" and len(words) > 1:
                    block = "thing"
                    current = self.things.setdefault(words[1], {"fields": {}, "all_fields": set(), "rules": [], "file": path})
                elif words[0] == "do" and "(" in line:
                    m = re.match(r"do\s+(\w+)\((.*)\)", line)
                    if m:
                        self.dos[m.group(1)] = [a.split(":")[0].strip() for a in split_data(m.group(2))]
                elif words[0] == "states" and len(words) > 1:
                    thing, _, field = words[1].partition(".")
                    block = "states"
                    current = {"thing": thing, "field": field, "moves": [], "unknown": [], "file": path, "line": number}
                    self.machines.append(current)
                continue
            text = line.strip()
            if block == "thing":
                named = re.match(r"(?:has\s+|->\s*)?(\w+)\s*:", text)
                if named:
                    current["all_fields"].add(named.group(1))
                m = re.match(r"(\w+)\s*:\s*([^,]+?)(?:\s*=\s*([\w-]+))?\s*(?:,.*)?$", text)
                if m and "|" in m.group(2):
                    choices = [c.strip() for c in m.group(2).split("|")]
                    current["fields"][m.group(1)] = (choices, m.group(3))
                elif text.startswith("rule "):
                    current["rules"].append(text[5:])
            elif block == "states":
                m = re.fullmatch(r"from\s+([\w-]+)\s+to\s+([\w-]+)\s+by\s+(\w+)(?:\s*\((.*)\))?", text)
                if m:
                    data = None if m.group(4) is None else split_data(m.group(4))
                    current["moves"].append((m.group(1), m.group(2), m.group(3), data, number))
                else:
                    current["unknown"].append((number, text))


def analyse(spec, machine):
    """The states, start, moves with `any` expanded, notes per state, and the problems found."""
    problems = []
    name = f"{machine['thing']}.{machine['field']}"
    thing = spec.things.get(machine["thing"])
    choices, start = (None, None)
    if thing is None:
        problems.append(f"No thing {machine['thing']} in the files read")
    elif machine["field"] not in thing["fields"]:
        problems.append(f"{name} is not a field with choices (a | b | c)")
    else:
        choices, start = thing["fields"][machine["field"]]
        if start is None:
            problems.append(f"{name} has no default, so no state is marked as the start")
    for number, text in machine["unknown"]:
        problems.append(f"Line {number} is not a move: {text}")

    named = [s for f, t, _, _, _ in machine["moves"] for s in (f, t) if s != "any"]
    states = list(choices) if choices else list(dict.fromkeys(named))
    for s in dict.fromkeys(named):
        if s not in states:
            problems.append(f"{s} is used in a move but is not one of the choices of {name}")
            states.append(s)

    # The data of each event: written on a move, or else the arguments of its do after the first.
    data = {}
    for _, _, by, written, number in machine["moves"]:
        if written is None:
            continue
        if by in data and [name_of(p) for p in data[by]] != [name_of(p) for p in written]:
            problems.append(f"Line {number}: {by} carries other data than on an earlier move")
        else:
            data.setdefault(by, written)
    events = list(dict.fromkeys(by for _, _, by, _, _ in machine["moves"]))
    for by in events:
        if by in spec.dos:
            arguments = spec.dos[by][1:]
            if by in data and [name_of(p) for p in data[by]] != arguments:
                problems.append(f"The data of {by} ({', '.join(name_of(p) for p in data[by])}) "
                                f"is not the same as the arguments of do {by} ({', '.join(arguments)})")
            data.setdefault(by, arguments)
        else:
            data.setdefault(by, [])

    for by in events:
        names = [name_of(p) for p in data[by]]
        if by not in spec.dos and thing is not None:
            for n in names:
                if n not in thing["all_fields"]:
                    problems.append(f"{by} carries {n}, but {machine['thing']} has no field {n} to store it in")
        targets = {}
        for f, t, b, _, _ in machine["moves"]:
            if b == by:
                targets.setdefault(f, set()).add(t)
        if machine["field"] not in names:
            for f, ts in targets.items():
                if len(ts) > 1:
                    problems.append(f"{by} leads from {f} to more than one state, so it must carry {machine['field']}")
                    break

    moves = {}  # (from, to) -> [by]
    for f, t, by, _, number in machine["moves"]:
        if t == "any":
            problems.append(f"Line {number}: \"any\" is only allowed as the first state")
            continue
        for source in ([s for s in states if s != t] if f == "any" else [f]):
            by_list = moves.setdefault((source, t), [])
            if by not in by_list:
                by_list.append(by)

    notes = {}
    if thing:
        for rule in thing["rules"]:
            m = re.match(rf"{re.escape(machine['field'])}\s+([\w-]+)\s+(.+)", rule)
            if m and m.group(1) in states:
                notes.setdefault(m.group(1), []).append(m.group(2))

    reachable = set()
    if start in states:
        queue = deque([start])
        reachable.add(start)
        while queue:
            here = queue.popleft()
            for (f, t) in moves:
                if f == here and t not in reachable:
                    reachable.add(t)
                    queue.append(t)
        for s in states:
            if s not in reachable:
                problems.append(f"{s} cannot be reached from the start, {start}")
    stuck = [s for s in states if not any(f == s for f, _ in moves)]
    return {"name": name, "states": states, "data": data, "start": start, "moves": moves, "notes": notes,
            "ends": stuck, "problems": problems, "file": machine["file"], "line": machine["line"]}


def event(m, by, types=True):
    pieces = m["data"].get(by) or []
    if not pieces:
        return by
    return f"{by}({', '.join(p if types else name_of(p) for p in pieces)})"


def mermaid(m):
    ident = {s: "s_" + re.sub(r"\W", "_", s) for s in m["states"]}
    out = ["stateDiagram-v2", "  direction LR"]
    for s in m["states"]:
        out.append(f'  state "{s}" as {ident[s]}')
    if m["start"] in ident:
        out.append(f"  [*] --> {ident[m['start']]}")
    for (f, t), by in m["moves"].items():
        label = ", ".join(event(m, b, types=False) for b in by).replace(":", "#58;")
        out.append(f"  {ident[f]} --> {ident[t]}: {label}")
    for s, texts in m["notes"].items():
        out.append(f"  note right of {ident[s]}: {'<br/>'.join(texts)}")
    return "\n".join(out)


PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
  :root {{ color-scheme: light dark; --line: #8884; --warn: #b45309; }}
  body {{ font: 15px/1.5 system-ui, sans-serif; max-width: 980px; margin: 2rem auto; padding: 0 1rem; }}
  h1 {{ font-size: 1.4rem; margin-bottom: .2rem; }}
  .from {{ color: GrayText; margin-top: 0; }}
  section {{ border-top: 1px solid var(--line); margin-top: 2rem; padding-top: 1rem; }}
  h2 {{ font-size: 1.15rem; font-family: ui-monospace, monospace; }}
  .diagram {{ overflow-x: auto; padding: .5rem 0; }}
  table {{ border-collapse: collapse; margin: .5rem 0; }}
  th, td {{ text-align: left; padding: .2rem 1rem .2rem 0; border-bottom: 1px solid var(--line); }}
  td {{ font-family: ui-monospace, monospace; }}
  .problems {{ color: var(--warn); }}
  pre {{ background: #8881; padding: .6rem; overflow-x: auto; }}
</style>
</head>
<body>
<h1>{title}</h1>
<p class="from">From {sources}</p>
{sections}
<script type="module">
  import mermaid from "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs";
  const dark = matchMedia("(prefers-color-scheme: dark)").matches;
  mermaid.initialize({{ startOnLoad: false, theme: dark ? "dark" : "default", securityLevel: "strict" }});
  await mermaid.run({{ querySelector: ".mermaid" }});
</script>
</body>
</html>
"""


def section(m):
    e = html.escape
    rows = "".join(f"<tr><td>{e(f)}</td><td>{e(t)}</td><td>{e(', '.join(event(m, b) for b in by))}</td></tr>"
                   for (f, t), by in m["moves"].items())
    parts = [f"<section><h2>{e(m['name'])}</h2>",
             f"<p class=\"from\">{e(m['file'])}, line {m['line']}. Start: {e(m['start'] or 'not given')}."
             + (f" No way out of: {e(', '.join(m['ends']))}." if m["ends"] else "") + "</p>"]
    if m["problems"]:
        parts.append("<ul class=\"problems\">" + "".join(f"<li>{e(p)}</li>" for p in m["problems"]) + "</ul>")
    parts.append(f"<div class=\"diagram\"><pre class=\"mermaid\">{e(mermaid(m))}</pre></div>")
    parts.append(f"<table><tr><th>From</th><th>To</th><th>By</th></tr>{rows}</table>")
    if m["notes"]:
        parts.append("<p>Rules on states: " + "; ".join(
            f"<code>{e(s)}</code> {e(t)}" for s, ts in m["notes"].items() for t in ts) + ".</p>")
    parts.append(f"<details><summary>Mermaid</summary><pre>{e(mermaid(m))}</pre></details></section>")
    return "\n".join(parts)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("files", nargs="+", help=".qspec files")
    parser.add_argument("-o", "--output", help="the HTML file to write; standard output if left out")
    parser.add_argument("--mermaid", action="store_true", help="print only the Mermaid text of each machine")
    args = parser.parse_args()

    spec = Spec()
    for path in args.files:
        spec.load(path)
    machines = [analyse(spec, m) for m in spec.machines]
    for m in machines:
        for p in m["problems"]:
            print(f"{m['file']}:{m['line']}: {m['name']}: {p}", file=sys.stderr)
    if not machines:
        print("No states blocks found", file=sys.stderr)
        return 1

    if args.mermaid:
        text = "\n\n".join(f"%% {m['name']}\n{mermaid(m)}" for m in machines) + "\n"
    else:
        names = ", ".join(m["name"] for m in machines)
        text = PAGE.format(title=html.escape(f"States: {names}"),
                           sources=html.escape(", ".join(args.files)),
                           sections="\n".join(section(m) for m in machines))
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(text)
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
