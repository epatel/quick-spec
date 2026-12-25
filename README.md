# QSpec

A compact notation for telling AI agents what to build.

You describe a thing once, in a **spec**. A **lens** says what each part of it becomes: a database, an API, a screen,
a C program. One spec goes through many lenses.

```mermaid
flowchart LR
  S[ledger.qspec] --> D[ledger.cli.qspec]
  X[ext/cli.qspec] --> D
  D --> A((AI agent))
  L1[lens c] --> A
  L2[lens rust] --> A
  A --> C[C program]
  A --> R[Rust program]
```

The idea comes from C macros, where one file of declarations can be included many times and mean something new each time.

## A taste

```
thing Account
  name: text, unique, 1 to 20 characters from a-z 0-9 and -

thing Limited is Account                 # is-a
  floor: int, -100000000000 to 0
  rule balance is never below floor

thing Ledger
  has accounts: Account*                 # has-a

do open(ledger: Ledger, name)
  fail exists "Account {name} already exists" if ledger has an account called name
  create Account(name) in ledger
```

A plain line is exact. `~` leaves the how to the agent. `??` means undecided, so the agent must ask.

[QSPEC.md](QSPEC.md) describes the whole language in a few minutes of reading.

## What is here

| Path | Holds |
|---|---|
| `QSPEC.md` | The language |
| `initial-idea.md` | The note the project started from |
| `WORKING.md` | Rules for an agent, so that the specs stay true while the code changes. Copy them into your project |
| `ext/` | Extra words: `ui`, `api` and `cli` for one kind of output, `states` for things that move between states |
| `lenses/` | `sql`, `rest`, `ui`, `c`, `rust`, and `program`, the base of the last two |
| `examples/board/` | A team task board: spec, UI details and API details. No built version is kept here |
| `examples/ledger/` | A money ledger for the command line, built in C and in Rust from the same spec |
| `utils/` | Colours for `.qspec` files in VS Code and in Finder's Quick Look, and state diagrams as an HTML page |

## Use it

No tool is needed. Ask an AI agent, for example:

> Read QSPEC.md, then examples/board/make.qspec and the files it uses. Carry out the line `make ui from board.ui into board.html`.

To check a program against its spec later:

> Read QSPEC.md, then assess the make lines in examples/ledger/make.qspec.

## Try the ledger

Needs a C compiler, `make`, Rust 1.87 or newer, and Python 3. Only tested on macOS.

```sh
make -C examples/ledger/c all test
(cd examples/ledger/rust && cargo build --release && cargo test)
python3 examples/ledger/accept.py c=$PWD/examples/ledger/c/ledger rust=$PWD/examples/ledger/rust/target/release/ledger
```

The last command runs the same checks on both programs, then compares them on 1,600 random commands.

## Status

A draft; the notation still changes.

- Agents that saw only the QSpec files built the ledger in C and in Rust, from draft 0.3, before the first commit here. The two programs behave the same in the tests.
  Since then they have been fixed and extended with the spec, not built again, and no record of the first build is kept.
- An agent given the spec and the programs found a planted mismatch, and two real bugs the tests had missed.
  In a second test, of `assess` in draft 0.6, another agent found all three planted faults while the programs' own tests passed. The wording has been made clearer since.
- **QSpec has not been shown to beat plain prose.** One agent built the board's page from QSpec (draft 0.5), another from a prose brief with the same content.
  Of 29 checks fixed in advance, the prose page passed 29 and the QSpec page 28, with one partly met. The QSpec files were about 15% shorter,
  but the agent also had to read the language page. It was one agent on each side, and the author of both versions did the scoring.
- **Nor has it been shown to stay up to date better than prose.** Four copies of the Rust ledger, two with a QSpec and two with a prose spec, got the same
  five everyday requests, each in a fresh session, and none mentioned the spec. All 20 changes updated the spec, and no spec contradicted its program on a new feature.
  Small gaps left by the changes: 2 with QSpec and 2 with prose; with the rules in `WORKING.md`, or the same rules written for prose, 0 and 1.
  That is one run of each, on a small program, and every copy's `CLAUDE.md` pointed to the spec. A brief that nothing points to was not tested.
- What can be recommended so far works with either notation: keep the spec in the repo, point to it from `CLAUDE.md`, change it with the code, and assess it.
- The board page test found two gaps in the board spec: no way to set a due date, and an unclear card page. Both are fixed, but nothing has been built from the fixed spec.
- Not tested with a fresh agent: the board's API details; the `sql`, `rest` and `ui` lenses; the `states` extension and the data its events carry;
  `assess` in its present wording; and the main idea, one spec with many lenses: whether QSpec helps when one change must reach several outputs.
- The numbers above come from runs outside this repository. Their transcripts and scoring are not kept here.
