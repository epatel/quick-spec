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
  L3[lens python] --> A
  A --> C[C program]
  A --> R[Rust program]
  A --> P[Python program]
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
| `lenses/` | `sql` and `sqlite` for databases; `rest` for an API description and `fastapi` for a server in Python; `ui` for a page on its own and `browser` for the page of an app with a server; `model` for a simulation in JavaScript; `c`, `rust` and `python` for command line programs, with `program` as their base |
| `examples/board/` | A team task board: spec, UI details and API details. No built version is kept here |
| `examples/ledger/` | A money ledger for the command line, built in C, Rust and Python from the same spec |
| `site/` | The [web page](https://epatel.github.io/quick-spec/) and `setup.md`, the instructions an agent follows. Published by a push to `main` |
| `utils/` | Colours for `.qspec` files in VS Code and in Finder's Quick Look, and state diagrams as an HTML page |

## Start in your own project

Open your AI agent in the project and paste this:

> Read https://epatel.github.io/quick-spec/setup.md in full (curl -fsSL prints it as it is) and follow it to set up QSpec in this project.

It adds the language files in `qspec/`, a note in `CLAUDE.md` or `AGENTS.md`, and a first draft of a spec in `spec/`.

To get a newer draft later, paste this:

> Update QSpec in this project: read https://epatel.github.io/quick-spec/setup.md in full (curl -fsSL prints it as it is) and follow it. Show me what changed before you copy anything.

Your specs are not touched, and lenses you have added are kept. Afterwards, assess the make lines to see whether a changed lens affects your code.

## Use it

No tool is needed. Ask an AI agent, for example:

> Read QSPEC.md, then examples/board/make.qspec and the files it uses. Carry out the line `make ui from board.ui into board.html`.

To check a program against its spec later:

> Read QSPEC.md, then assess the make lines in examples/ledger/make.qspec.

## Try the ledger

Needs a C compiler, `make`, Rust 1.87 or newer, and Python 3.9 or newer. Only tested on macOS.

```sh
make -C examples/ledger/c all test
(cd examples/ledger/rust && cargo build --release && cargo test)
(cd examples/ledger/python && python3 -W error -m unittest)
python3 examples/ledger/accept.py c=$PWD/examples/ledger/c/ledger rust=$PWD/examples/ledger/rust/target/release/ledger python=$PWD/examples/ledger/python/ledger
```

The last command runs the same checks on every program, then compares them on 1,600 random commands.

## Status

A draft; the notation still changes.

- Agents that saw only the QSpec files built the ledger in C and in Rust, from draft 0.3, before the first commit here. The two programs behave the same in the tests.
  Since then they have been fixed and extended with the spec, not built again, and no record of the first build is kept.
- An agent given the spec and the programs found a planted mismatch, and two real bugs the tests had missed.
  In a second test, of `assess` in draft 0.6, another agent found all three planted faults while the programs' own tests passed.
  With the present wording, an agent found all 11 problems planted in the C, Rust and Python programs and an `accept` line, one of them only as suspected, again with every test passing.
  It wrongly said that a test did not cover a fault, when the test expected it. A second agent, given the untouched ledger, raised no false alarm. It did find a line in the Python lens
  that the program does not follow and five places where the spec can be read in more than one way, and the first agent mentioned none of these. The lens line and all five places are now settled. One run each, with faults chosen by the author.
- **QSpec has not been shown to beat plain prose.** One agent built the board's page from QSpec (draft 0.5), another from a prose brief with the same content.
  Of 29 checks fixed in advance, the prose page passed 29 and the QSpec page 28, with one partly met. The QSpec files were about 15% shorter,
  but the agent also had to read the language page. It was one agent on each side, and the author of both versions did the scoring.
- **Nor has it been shown to stay up to date better than prose.** Four copies of the Rust ledger, two with a QSpec and two with a prose spec, got the same
  five everyday requests, each in a fresh session, and none mentioned the spec. All 20 changes updated the spec, and no spec contradicted its program on a new feature.
  Small gaps left by the changes: 2 with QSpec and 2 with prose; with the rules in `WORKING.md`, or the same rules written for prose, 0 and 1.
  That is one run of each, on a small program, and every copy's `CLAUDE.md` pointed to the spec. A brief that nothing points to was not tested.
- What can be recommended so far works with either notation: keep the spec in the repo, point to it from `CLAUDE.md`, change it with the code, and assess it.
- The board page test found two gaps in the board spec: no way to set a due date, and an unclear card page. Both are fixed; the page has not been built again since.
- An agent that saw only the QSpec files (draft 0.8) built the board's SQL and its API description in one go. They met all 27 checks written before
  its output was read, and the SQL ran in PostgreSQL. There was no prose version to compare with. It was one run, scored by the author of the spec.
- **Nor has it been shown to keep several outputs in step better than prose.** Six copies of the board, three with a QSpec (draft 0.8) and three with a prose spec,
  started from the same SQL and API description and got the same four requests, each in a fresh session, and none named a file. After every request, in all six,
  the SQL and the API agreed with each other and the spec had been updated. One prose copy gave an action another name in the spec than in the API.
  Two QSpec copies, told to rename cards to tasks everywhere, also changed the examples in the shared language files.
  The QSpec sessions cost about 17% more. The prose spec also said how things become SQL and an API, which most briefs do not,
  and the author of both specs wrote the requests and the checks.
- **Lenses did carry the conventions of one app over to the next, and so did an example.** A second app, lending equipment, was built and then changed once,
  three times each from a QSpec with the existing lenses, from a prose brief with the finished board app to follow, and from the brief alone.
  All nine did what the spec says, and SQL, API and page agreed. With the lenses or the example, the SQL and API followed the board's conventions and came out nearly the same every time;
  with the brief alone they did not, and nobody had told it to. QSpec cost least: $2.06 per copy, against $2.73 with the example and $2.27 with the brief alone.
  After the change, one QSpec copy let an extended loan overlap another one, which the request had not mentioned but the other eight prevented.
  It was a small app, three runs of each, and the author wrote both specs and the checks.
- That test also covered the `ui` lens of draft 0.8, and `states` events that carry data without a `do` of their own. All three QSpec copies got those events right.
  But the `ui` lens turned every list of things with a choice field into columns, also where a plain sorted list was wanted.
- Draft 0.9 settles that, and other points those agents had to guess: columns come only from `group`, what a `do` answers, what `allow` does to a list, and who "me" is.
  One agent that saw only the QSpec files built the lending app from it, once. It guessed none of these again, except whether the notes of a loan you may not read are refused or left out.
  That is now settled too, as refused. The board, which does use `group`, was then built once in the same way, as SQL, API and page, and met its checks.
- **`= nothing` was read as meant.** One agent built a small desk app that uses it, as a Python program and an API description, and met all 10 checks written beforehand. It cleared optional fields and links,
  undid everything when a rule forbade it, and reported a line that tried to clear a required field. Writing that spec showed that `QSPEC.md` checked rules after each step,
  so taking a desk would have failed halfway. The agent checked them at the end anyway. Draft 0.10 says so, and has not been given to a fresh agent.
- **A new language took one short lens.** An agent that saw only the QSpec files built the ledger in Python from `lenses/python`, for $1.00. It passed all 101 acceptance checks at once
  and matched the C and Rust programs on 1,600 random commands. Reading the code and trying odd input then showed a crash on numbers with thousands of digits, and
  that the spec did not say text must be UTF-8. Both are fixed, and `accept.py` now checks them.
- The setup prompt was tried with three fresh agents: in an empty project, in one with code, and in one with an older QSpec and a lens its owner had changed.
  All three did what was wanted, and the last one asked before replacing anything. It took a line that a newer draft had dropped to be the owner's own,
  and the second put requirements in comments. The instructions now warn about both, and have not been tried again.
- **Lenses can build on lenses.** `fastapi` starts from `rest` and `sqlite` from `sql`. A fresh agent built a small app with a server and a page from them (draft 0.11), and another built a kiln controller with `model`.
  The model passed all 49 checks and the page all of its checks in Chrome. The server passed 72 of 74: an id or a cursor that cannot exist gave a bare error. The lens now covers that, and a second build from it no longer had the fault.
  A third agent then added a field: the spec first, a new migration at the end, and the data of an old database kept. The lines about the answers in OpenAPI and about unknown ids in `model` were added afterwards and are not tested.
- **Draft 0.12 comes from use in a real project**, a FastAPI and SQLite app that already existed. It adds `not stored`, `json`, names for a `do`, its arguments and its fails in a lens, lenses that belong to one app,
  and an `assess` that lists what it covers and keeps behaviour and form apart. In `rest`, a `do` that only deletes is now DELETE and one that only reads is GET, and what a caller may not read is 404 instead of 403.
  An agent that assessed a copy of that project found all four planted faults, which its tests missed, and a fifth in a deploy script that no `make` line covers. It took nothing that is `not stored` for a missing table or path.
  Other agents built a room booking app and a server for the DELETE and GET rules, and met all 46 and 39 checks. Their reports led to more changes, such as `GET /people/me` for who is logged in,
  so the booking app was built once more from the result: 47 of 47, and its page then offered only what each person may do. The specs, the faults and the checks are the author's.
- **Code that no spec covers now has a place.** An agent was asked to fix a real layout bug in that project's page, in a part without a spec, and the request did not mention specs. It fixed the bug, wrote one spec line for what was asked,
  and noted the rest of the area as `unspecified` under the `make` line. A second agent, which assessed the result, saw that another such line, added as a trap, named nothing that exists, reported none of the listed parts as faults,
  and named the other parts that have no spec. One run each. That a `make` line carried out again leaves such parts alone is not tested, nor is the word `over` for dialogs.
- Not tested at all: large apps, and people other than the author writing the specs.
- The numbers above come from runs outside this repository. Their transcripts and scoring are not kept here.

## License

[MIT](LICENSE)
