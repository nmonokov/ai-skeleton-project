# AI Skeleton Project

Brings Project Harness and a catalog of skills, agents and rules into projects that are built with Claude Code. Design
and reasons: [docs/design.md](docs/design.md). For people: [README.md](README.md). For Claude in a project:
[ADOPT.md](ADOPT.md).

| Path | Holds |
|---|---|
| `harness/` | the code copied into every project; standard library only |
| `catalog/` | all templates: agents, skills, rules; `catalog.json` lists them with groups and licenses. The group `harness` holds the way of working |
| `catalog/project/` | CLAUDE.md, settings with the hooks, and git files a project starts with |
| `bootstrap.py`, `ADOPT.md`, `.claude/skills/new-project/` | bring all this into a project |
| `example/` | an invented project in the middle of work, made by running the harness |
| `evals/` | blind tests of whether the parts of `catalog/` help; the method is in `evals/README.md` |
| `tests/` | `python -m unittest discover -s tests`; `.github/workflows/tests.yml` runs them on three systems |

## Rules

- "New project" from the owner means the `new-project` skill. The project gets its own folder.
- The repository is public: no names, paths, hosts or quotes from the owner's projects.
- An improvement found in a project comes back here in general form. Compare with `.claude/catalog-origin.json` of that
  project, show the owner the difference, then change the catalog.
- A change to `harness/` comes with a test. A change to a document type or command also changes `docs/design.md`,
  `catalog/rules/harness.md`, the skills of the group `harness` and the parts that name it.
- A changed part that `example/` holds is copied there again; `tests/test_example.py` names it.
- Only the group `harness` is installed everywhere. A text that names another part says what happens without it.
- The folder of the documents is `FOLDER` in `harness/documents.py`. Code makes paths from it; texts and tests write
  `project/`.
- Use the words of Claude Code for its features. Texts for people are plain: explain or avoid words such as remote and
  gate.
- Code runs on Windows, Linux and macOS, with Python 3.10 and newer.
- Skills are checked with `python harness/skillcheck.py <folder>`.
- Set `HARNESS_HOME` to a temporary folder when you try the harness, or the trial project shows up in the owner's
  dashboard.
- Chat with the owner is Russian; files are English.
