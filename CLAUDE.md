# QSpec

A notation for specifications read by AI agents. Read `QSPEC.md` before touching any `.qspec` file; it is the whole language.

## Where things go

- `*.qspec` in an example: what exists in that app. `name.ui.qspec` and the like: details for one field, or one target.
- `ext/`: new words for a field, usable in any app. `lenses/`: how to produce an output, for any app.
- Nothing about one app belongs in `ext/` or `lenses/`.

## Changing the language

- Keep the core small. Try an extension or a detail file before adding to `QSPEC.md`.
- Bump the draft number in the title of `QSPEC.md` with every change to its meaning.
- Then bring `ext/`, `lenses/` and `examples/` in line, the status in `README.md`, and the grammar in `utils/` (see `utils/README.md`).
- A requirement never goes in a `#` comment. Write it as a plain line.
- The best test is a fresh agent that gets only the QSpec files, builds something, and reports what it had to guess.
  Do not tell it what you expect or what changed. Say clearly what has been tested this way and what has not.

## The ledger example

- The spec is the authority. To change behaviour, change the spec first, then both programs, then the tests.
- If the spec and a program disagree, ask which one is right unless it is obvious. Do not bend the spec to fit the code.
- `accept` lines are the user's decision. Propose them; never add one without a yes.
- The C and Rust programs must behave the same, except for accepted differences and wording the spec leaves open.

Build and test everything from the project root:

```sh
make -C examples/ledger/c all test
(cd examples/ledger/rust && cargo build --release && cargo test)
python3 examples/ledger/accept.py c=$PWD/examples/ledger/c/ledger rust=$PWD/examples/ledger/rust/target/release/ledger
```

`make test` in `c/` runs the tests twice, the second time with the address and undefined behaviour sanitizers.
