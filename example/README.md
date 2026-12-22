# Second Shelf: an example project

An invented online shop for used books, as Project Harness leaves a project in the middle of work. The commands of the
harness made every task, issue and page here. What you see is the checkout of the session that builds `T-0005`.

| Look at | To see |
|---|---|
| `project/MASTER.md` | the overview, to be read first: built by the script from the folders below |
| `project/discovery/discovery/checkout-and-payment.md` | a discovery that became four tasks, with the numbered rules they share |
| `project/tasks/in-progress/` | one of these tasks, half done: what it reads, its own Details, ticked steps, and Progress that lets the next session go on |
| `project/tasks/blocked/`, `planned/`, `canceled/` | the other tasks of that discovery; T-0006 starts with an open question about the provider |
| `project/tasks/completed/` | what one session carries: a page with its search, a cart, accounts, each with tests; and a small fix |
| `project/issues/open/`, `closed/` | a problem with its severity and the reason it was not fixed at once |
| `project/knowledge/CONTENTS.md` | the index of the knowledge base; each domain has one page here |
| `project/discovery/ideas/wish-list.md` | an idea that is still only an idea |
| `project/discovery/pictures/shop-sign.md`, `pictures/` | an added category: it works like Discovery, and its session drew the file itself |
| `CLAUDE.md`, `.claude/` | the instructions, rules, skills and agents, fitted to this project |
| `harness.json` | domains, categories, the check command |
| `shop/`, `tests/` | the code of the completed tasks and of the half that T-0005 has built. `python -m shop` opens it |

The folder `harness/` is left out: it holds the code from [`../harness`](../harness). The commits named in the tasks are not
here either. To try the commands, copy this folder and `../harness` into a new git repository.
