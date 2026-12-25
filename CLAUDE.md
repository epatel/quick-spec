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
- `site/index.html` repeats some of the language and of the status. Keep it in step with both. A push to `main` publishes the site.
- A requirement never goes in a `#` comment. Write it as a plain line.
- The best test is a fresh agent that gets only the QSpec files, builds something, and reports what it had to guess.
  Do not tell it what you expect or what changed. Say clearly what has been tested this way and what has not.

## The ledger example

- Follow `WORKING.md`: the spec first, then all three programs, then the tests, then assess.
- The C, Rust and Python programs must behave the same, except for accepted differences and wording the spec leaves open.

Build and test everything from the project root:

```sh
make -C examples/ledger/c all test
(cd examples/ledger/rust && cargo build --release && cargo test)
(cd examples/ledger/python && python3 -W error -m unittest)
python3 examples/ledger/accept.py c=$PWD/examples/ledger/c/ledger rust=$PWD/examples/ledger/rust/target/release/ledger python=$PWD/examples/ledger/python/ledger
```

`make test` in `c/` runs the tests twice, the second time with the address and undefined behaviour sanitizers.
