# QSpec, draft 0.12

QSpec is a compact notation for telling an AI agent what to build.
A **spec** says what exists, once. A **lens** says what each part of a spec becomes.
One spec goes through many lenses: SQL, API, UI, docs, tests.

## Spec

```
# comment
use people                      # bring in people.qspec, path relative to this file

thing Card is Item              # is-a: gets all fields, links and rules of Item
  title: text, max 80           # field: type, then constraints
  state: todo | doing | done = todo     # choice, with a default
  due: date?                    # optional
  has comments: Comment*        # has-a: owned, deleted together with its Card
  -> assignee: Member?          # refers to: both sides live on their own
  rule state done needs assignee        # must hold before and after every do

do add_card(board: Board, title)        # something that can happen
  create Card(title) in board

do assign(card: Card, to: Member)
  fail not_on_board "Not on this board" if to not in card.board.members
  card.assignee = to
  ~ let the new assignee know
```

**Links**

| Write | Means | If the source is deleted |
|---|---|---|
| `thing A is B` | Every A is also a B, and is listed among them | - |
| `has name: B` | A owns B; a B belongs to exactly one A | B is deleted |
| `-> name: B` | A refers to B | B stays |

**If the target of `->` is deleted:** an optional or many link drops it. A link to exactly one refuses the delete.
So does any delete that would break a `rule` or leave a `+` link empty.

**How many:** `B` exactly one, `B?` zero or one, `B*` any number, `B+` at least one.

**Owner:** an owned thing can reach its owner by the owner's name in lower case: `card.board`.

**Types:** `text int decimal bool date datetime json`, a choice `a | b`, or any thing. Every thing has an `id`.
A definition kept in another file stays there, and the spec points to it: `settings: json, shaped by settings.schema.json`.
That is a constraint like any other.

**Not stored:** `thing Page, not stored` is the app itself, such as the server, or something that lives only while it runs, such as an open page.
It can have fields, links, rules and `do`s like any thing, but no database keeps it. What it owns is stored as usual, without a link back to it.

**Steps** in a `do` are pseudo code, run in order, all or nothing. `fail code "message" if ...` stops it.

- `create Card(title) in board` makes a Card owned by `board`. `title` fills the field or link of that name; `title: x` fills it with `x`.
- `card.due = nothing` clears an optional field or link.
- `delete card` deletes it, with what it owns. The links above say what happens to the rest.
- An argument without a type takes it, with its constraints, from the field or link of the same name on the thing the `do` creates or changes.
- A value that breaks a constraint is refused before the `do` starts.
- Rules are checked after the last step, not between steps. If one is broken then, the `do` stops and nothing has changed.
  Add a `fail` to give it a code and message.

Constraints, rules and conditions are short plain English. A spec is named by its file, a lens by its `lens` line.

## Extensions and details

The core above is enough for many specs. When a field such as UI or API needs more words, an **extension** defines them,
and a spec or a **detail file** uses them. A spec uses one for what exists, such as states; a detail file for one output, such as UI or API. Load them only when the job needs them.

```
# ext/ui.qspec
ext ui
  word screen <Name> shows <Thing>: a full view of one Thing
  word hide <parts>: never show these parts
```

```
# board.ui.qspec
use board
use ../../ext/ui

screen BoardPage shows Board    # a word from the extension
with Card                       # more about something that already exists
  hide due
```

- `word` gives the form, then the meaning. `<...>` is filled in by the writer.
- `with X` adds lines to a thing, a field or link (`with Card.state`) or a `do`. It also reaches every thing that is an X.
- Added steps go last. `first` in front of a step puts it before the existing ones.
- Details only add. If one contradicts the spec it is about, report it.
- If no word fits, write a plain line or a `~` line. No extension is needed for that.
- A spec never mentions its detail files, so it works without them.
- If two extensions in use define the same word, write which one: `ui.hide`.

## How exact

| Write | Means |
|---|---|
| a plain line | Exact. Do this, with these names. |
| `~ line` | Intent. The agent decides how. |
| an indented line | More about the line above it. |
| `# comment` | A note for people. Never a requirement. |
| `?? line` | Undecided. Ask; do not guess. |
| `accept "difference": reason` | A known difference from the spec that is allowed to stay. |
| nothing | Take the conventional choice, and list it when reporting. |

**Accepted differences** go in a detail file, so they hold only for what is made from that file:

```
# ledger.rust.qspec
use ledger.cli
accept "when standard output is closed before the start, lost output is not reported and the exit status is 0": Rust replaces a closed output with /dev/null before the program runs, and detecting that needs unsafe code
```

- `accept` covers exactly the difference it describes, nothing near it.
- Only a person decides to accept. An agent may propose one, but never adds it by itself.

## Lens

```
lens sql
  ~ PostgreSQL, plain DDL
  thing        => table {many}, snake_case
  field        => column {name}
  field: text  +> type text
  has          => foreign key {of.one}_id on the part, on delete cascade
  Card.due     => column due_on
```

- The left side matches a part of a spec: `thing`, `field`, `is`, `has`, `->`, `rule`, `do`, `argument`, `fail`.
- Narrow it with a type (`field: text`), a count (`-> *`), `thing: not stored`, or a name: `Card`, `Card.due` for a field or link,
  `assign` for a `do`, `assign.to` for its argument, `assign.not_on_board` for its fail.
  A line with a name is about one app, so it goes in a lens of that app's own, kept with its specs: `lens board_api is rest`.
- `=>` only the most specific matching line applies; `+>` adds to the less specific one instead of replacing it, and wins where they disagree.
  So to change one detail for one app, write `assign.not_on_board +> 409 instead of 422`. With `=>` the rest of the shared line is gone too.
  Name beats type, count or `not stored`, which beats a bare part. `*` also matches `+`, but `+` is more specific.
- `{name}` is the matched part's name as written, `{one}` its singular, `{many}` its plural.
  `{of}` is the thing it belongs to; for a `do`, the thing of its first argument, if that is a thing. `{of.one}` and `{of.many}` work too.
- `=> skip` produces nothing.
- A lens that has `use ext/ui` carries out those words as the extension defines them. It needs a line only to say more: `screen => ...`.
- Where a detail file and a lens disagree, the detail file wins.
- `id`, the link to the owner, constraints, defaults, steps and `~` lines come along with the part they sit on.
  So do the arguments and fails of a `do`, in the form the language or format gives them, unless a line of their own matches them.
- Any other part that no line matches is not produced. Report it.
- `lens b is a` starts from lens `a`. For the same left side, `=>` in `b` replaces the line from `a` and `+>` adds to it.
  Where their `~` lines disagree, `b` wins; the others from `a` still hold.
- If the target language reserves a name, put the thing's name in front (`ledger_open`) and report it.
- Names of things, lenses and the like have letters, digits and `_`. File names are free.

## Make

```
make sql from board into schema.sql
make ui from board.ui into board.html
```

Paths are relative to the file with the `make` line.

Apply lens `sql` to spec `board`, and everything it uses, and write the result.
If `page.qspec` says `use saves`, then `make browser from page into web/` covers all of `saves` too, not only `page`.
Naming a detail file brings in the spec it is about.

**What the spec does not cover yet**, in code that was there before the spec, is noted under the `make` line:

```
make browser from page into web/
  unspecified "the drawing: its parts and how they move"
```

- Leave those parts as they are when you carry out the line. They are not wrong, and not extra.
- An agent may add such a line by itself, since it only says what is true. It never does so for something new, which goes in the spec.
- A spec line always wins. When a part gets its spec, the `unspecified` line goes.

## Assess

To assess a `make` line is to check it instead of carrying it out: does what is at `into` still match the spec and the lens?

- First list the spec files each `make` line covers, with those they use.
- The spec is the authority. Go through it line by line, read the result, and run it where you can, on a copy.
  A passing test is not proof. A test that expects something other than the spec is a difference too.
- Look both ways: what the spec says and the result does not do, and what the result does that nothing in the spec asks for.
  Conventional choices are not faults. A feature, limit or rule that a user would notice is.
- For each `unspecified` line, say if what it names is still there and still has no spec. Do not report those parts as differences.
  If something else at `into` has no spec, name it, so that it can get a spec or a line of its own.
- For each difference give the spec line, the place in the result, what each one says, and how to see it.
  Sort them: confirmed, suspected, and unclear, where the spec can be read in more than one way.
  Keep two kinds apart: **behaviour**, what the product does or refuses, and **form**, such as a path, a status code or a name that only the lens asks for.
- List the spec lines that no `make` line you assess produces anything for, such as a rule about a deploy.
- When several results come from the same spec, report a shared difference once, and report where they differ from each other.
- List accepted differences apart, and any `accept` that no longer occurs.
- Change nothing, and do not decide which side is right. If nothing is at `into`, say so.
