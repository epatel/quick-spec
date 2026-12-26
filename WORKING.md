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
| how this app is produced, such as its own paths or status codes | a lens of its own, next to the spec |
| how every app is produced | the shared lens |
| how the code is written, with no difference anyone can notice | the code only |

- A bug where the spec is right and the code is wrong is fixed in the code only.
- A choice you had to make that a user would notice goes in the spec too: a plain line if it matters exactly, `~` if it does not.
- Keep the spec short. Do not copy details of the code into it.

## When no spec covers what you change

This is common in code that is older than its spec, and holds for bug fixes too. Do both:

1. Write what you were asked for, or had to decide, in the spec or a detail file, if a user would notice it. One line is enough.
   Do not specify the whole area.
2. Note the rest of the area under the `make` line, unless it is there already: `unspecified "the charts"`. Do not use it for what you add or decide now.

## When spec and code already disagree

Do not quietly change either one. Show the difference and ask which is right.
A difference that is to stay is written down, and only a person decides that:

- **Form**, such as a path or a status code that the shared lens would write in another way: a line in the app's own lens,
  `lens board_api is rest`, which the `make` line then names. It has only the lines that differ, with `+>` to change a detail and keep the rest.
- **Behaviour** that the spec is right about, but this one output does not follow: an `accept` line.
