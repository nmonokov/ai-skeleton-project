# Documentation Style

What goes into a page and a code comment. `python harness` decides where a page lives, which sections it has and how long
it may be. If the project has the skills `stop-slop` and `cold-reader`, the prose follows them.

## Pages

- Open with two or three lines saying what the page covers. A page that takes longer to read than the code it describes
  has failed.
- Describe the present. No history of how it got here, no story of a session, no run logs.
- A change that makes a page false updates the page in the same task.
- Point at code by file and symbol, not by line number: lines move, and a stale pointer is a false claim. `file:line`
  belongs in reviews and agent reports, which describe one commit.
- A table where the reader compares, a numbered list where they follow steps, a paragraph only for reasons.
- A formula lives in the code. The page says in words what depends on what and names the function.
- A number lives in one place: a constant or the configuration. A page shows a value only where the reader needs it to
  decide, and names the constant.
- A fact from outside carries its source and the version it holds for. "Not verified" stays until someone verifies it.
- Quote a string from the screen exactly as it appears. If it is in another language, add its meaning once.

## README

What it is, how to install, configure and run it, every option with its default in one line. Architecture belongs in the
knowledge base.

## Code comments

- A comment says why. Remove one that repeats the code.
- A file opens with a line or two on what it owns, if its name does not already say so.
- A script says what it reads, what it writes, how to run it and which packages to install.
- A reason the knowledge base holds is cited as `[[domain/page]]`, not retold.
- A deliberate simplification carries `shortcut:` with its ceiling. Temporary code carries a cleanup marker.
- Code borrowed or relied on from elsewhere names its source: package and version, or URL.
- Behaviour of a library or engine that surprises a reader is cited by the title of its documentation entry.
