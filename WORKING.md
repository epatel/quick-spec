# Working with QSpec

Rules for an agent in a project that has `.qspec` files. Copy them into the project's `CLAUDE.md` or `AGENTS.md`, or point to this file.

The `.qspec` files are the source of what the product does. The code is made from them, and they stay true for as long as the code lives.

## When you are asked for a change

1. **Find the spec.** The `make` line whose `into` holds the code names the spec and the lens behind it.
2. **Change the spec first**, also when the request does not mention it. "Cards need a priority" is a change to `thing Card`.
3. **Then bring everything made from it in line**: every `make` line that uses the changed file, not only the output you were asked about.
4. **Assess** the `make` lines you touched, as `QSPEC.md` describes.
5. **Say in your summary** which spec lines changed, or why none had to.

## Where a change goes

| The change is about | It goes in |
|---|---|
| what exists or what can happen | the spec |
| one output of this app, such as its screens or its API | that output's detail file |
| how every app is produced | the lens |
| how the code is written, with no difference anyone can notice | the code only |

- A bug where the spec is right and the code is wrong is fixed in the code only.
- A choice you had to make that a user would notice goes in the spec too: a plain line if it matters exactly, `~` if it does not.
- Keep the spec short. Do not copy details of the code into it.

## When spec and code already disagree

Do not quietly change either one. Show the difference and ask which is right.
A difference that is to stay becomes an `accept` line, and only a person decides that.
