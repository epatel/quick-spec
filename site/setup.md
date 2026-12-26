# Set up QSpec in a project

You are a coding agent. Set up QSpec in the project in the current directory. QSpec is a compact notation for
specifications: the files in `spec/` say what the product does, and the code is made from them.
Do the steps in order. Do not commit, and do not build anything yet.

## Step 1: Check the place

1. The current directory must be the root of a project. If it is not clear that it is, ask the user.
2. Look for `qspec/QSPEC.md` and `spec/`.
   - Neither: go on.
   - `qspec/QSPEC.md` is there: QSpec is already set up. Do Step 2 as an update, then Step 3, and skip Step 4 if `spec/` has files.
   - A `qspec/` or `spec/` that holds something else: stop, and ask the user which folder names to use instead.

## Step 2: Get the files

1. Download and unpack into a new temporary folder, not into the project:

   ```sh
   tmp=$(mktemp -d)
   curl -fsSL https://epatel.github.io/quick-spec/qspec.tar.gz -o "$tmp/qspec.tar.gz"
   tar -xzf "$tmp/qspec.tar.gz" -C "$tmp"
   ls -R "$tmp/qspec"
   ```

   It holds only text: `LICENSE`, `QSPEC.md`, `WORKING.md`, and `.qspec` files in `ext/` and `lenses/`. If you see anything else, stop and tell the user.
2. New: copy `$tmp/qspec` into the project as `qspec/`.
   Update: compare it with the project's `qspec/` first (`diff -r`). Show the user which files differ, and copy only after a yes:
   they may have changed files on purpose. A line that only the project has may be their own, or one that the newer draft has dropped.
   Do not claim to know which; ask. Never delete lenses or words they have added.
3. Delete the temporary folder.
4. Read `qspec/QSPEC.md` and `qspec/WORKING.md` in full.

## Step 3: Tell coming agents

Add this to the instruction file the project already has: `CLAUDE.md`, `AGENTS.md`, or both. If there is none, create the one that you read yourself.
Leave the rest of the file as it is, and skip this if the text is already there.

```markdown
## Specifications

The files in `spec/` say what this product does. Read `qspec/QSPEC.md` before touching any `.qspec` file,
and follow `qspec/WORKING.md` for every change: the spec first, then the code.
```

## Step 4: Draft the first spec

1. Ask the user what to start with. Offer a suggestion that fits the project:
   - **No code yet:** ask what the product should do, and what to make first.
   - **Existing code:** suggest one small part with clear edges. Describe what the code does today, not what it ought to do.
2. Write `spec/<name>.qspec`. Keep it short: what exists and what can happen.
   - Use `~` where the agent may decide how.
   - Use `??` for everything you do not know. Do not guess, and do not present a guess as the user's wish.
   - `#` is a note for people and never a requirement. Write a requirement as a plain line, indented under the line it adds to.
   - What is special for one output, such as screens, an API or a command line, goes in a file of its own, such as `spec/<name>.ui.qspec`.
3. Write `spec/make.qspec` with one `make` line per output. Paths are relative to that file, so the lenses are at `../qspec/lenses/` and the project root is `../`.
   Use a lens from `qspec/lenses/`. If none fits the project's language or framework, say so and offer to write a short one in `spec/`, next to the specs, so that an update of `qspec/` never touches it.
4. Existing code: `into` names the folder or file where that code already is.

## Step 5: Report, and stop

Tell the user, briefly:

- which files you added or changed
- the spec, with every `??` as a question
- what they can say next:
  - "Carry out the make lines in spec/make.qspec, and list what you had to guess." for something new
  - "Assess the make lines in spec/make.qspec." for existing code, and after an update that changed a lens

Wait for the user before you carry out a `make` line.
