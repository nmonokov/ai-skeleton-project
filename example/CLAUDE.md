# Second Shelf

An online shop for used books. Every book is one copy: once it is sold, it is gone.

Python 3.12, standard library only, no web framework. `python -m shop` opens the shop on this computer with a few sample
books. `python -m unittest discover -s tests` runs the tests. Money is a whole number of cents everywhere.

`shop/__main__.py` speaks HTTP and calls `Shop.answer` in `shop/app.py`, which picks the route. The domains have a module
each and get the database from `shop/store.py`. `shop/pages.py` makes all HTML.

The way of working is in `.claude/rules/harness.md`: where the truth is, what `python harness` owns, how sessions divide the
work.

## Agents

| Agent | Phase | Job |
|---|---|---|
| `scout` | both | Researches the web and returns ranked evidence with links |
| `product-manager` | discovery | Turns an idea into a problem, an outcome and the smallest useful version |
| `architect` | discovery | Decides structure and cuts discovery documents into tasks |
| `developer` | implementation | Writes the code and its tests for one task |
| `reviewer` | implementation | Checks a finished change against the task, for bugs, bloat and false documents |
| `code-base-master` | both | Explains how existing code and libraries work, with file:line |

## Skills and rules

| Skill or rule | When |
|---|---|
| `harness` | Always loaded; the way of working |
| `category-session` | A category session or the main session starts another session |
| `discovery-session` | Any numbered session outside Tasks, or cutting a document into tasks |
| `task-session` | Building a task, or any feature of the product |
| `github` | Anything on GitHub, and any git command that changes a remote or the history |
| `stop-slop` | Writing any prose: documents, comments, reports, replies |
| `cold-reader` | Every message to the owner, question, option list, agent report and agent prompt |
| `karpathy-guidelines` | Always loaded; guides every change |
| `docs-style` | Always loaded; writing pages and comments |
| `minimal-code` | Every coding task |
| `mark-for-cleanup` | Adding debug code, or cleaning up before a release |
| `manual-check-steps` | Something only a person, a device or a live system can confirm |
| `testing` | Always loaded; writing or judging tests |
| `coding-style` | Always loaded; writing code |
