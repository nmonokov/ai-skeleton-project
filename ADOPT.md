# Take what a project needs from here

Instructions for Claude. A person has opened their own project in Claude Code and asked you to bring the needed things
over from this repository, the skeleton. Work in their project. Change nothing in the skeleton.

Your job ends when the sessions of the project have started (step 8). **Build nothing of the product here**, not through
subagents either, even if the person described features or tasks are planned already: that is the job of those sessions.

## 1. Get the skeleton

The person gave a link or a folder. For a link: `git clone --depth 1 <link> <temporary folder outside the project>`.
Below, `<skeleton>` is that folder. Keep it until step 8.

You need Python 3.10 or newer and git. Where there is no command `python`, read `python3` for it in every command here.
Run in the top folder of the project itself, not in an extra git worktree of it.

## 2. Find out what the project is

Read what the person wrote, then the project itself if it has files: README, CLAUDE.md, other instructions, the package
file, the folders, the test command. Ask in one message only what is still missing:

- the name, and one or two sentences on what it is;
- the stack, if there is one, and the command that runs the tests. No tests yet: leave `--checks` out, tell the person
  that tasks will then merge without a check of the code, and propose tests as one of the first tasks;
- the language of the project's files. If it is not English, pass it with `--language`;
- categories beside Discovery, Ideas and Tasks. A category is a stream of work with its own sessions. Most projects
  start without extra ones.

Propose three to seven **domains** yourself. A domain is a part of the product that a person would name ("account",
"cart"), not a code layer ("utils", "api"). Domains can be changed later.

**Extra categories** go into `--categories`, separated by commas. The person chooses the names; a slash puts one
category inside another: `--categories "Assets,Assets/Music"` makes the category Assets with the category Music in it.
Every category works like Discovery, and only Tasks is different: the sessions of all others work freely in the main
checkout, write documents and make whatever files the topic needs.

**A project with an engine** (Unity, Unreal, Godot and the like). Settle this before anything else, and before you create
or open a project of the engine:

- **Is there one already?** Look in the folder for the engine's project file (`ProjectSettings/ProjectVersion.txt`,
  `*.uproject`, `project.godot`), ask which editor is open now, and on which folder. If one is open, ask whether it is
  the one to use.
- **Where does it lie in the repository?** In the top folder or in a folder such as `game/`. Moving it later breaks paths.
- Say what you will do in one sentence: "I use the project you have open in ..." or "There is none, so I would create one
  in `game/` with version ...". **Create a project only after a yes.** Never close an editor of the person.
- Large assets: decide about Git LFS before the first commit of them. The skill `github` has the steps.
- Keep the path of the project short on Windows, and the import cache out of git: add it to `.gitignore` before the first
  commit.
- Take the group `engine` in step 3. Its rule says how sessions share the editor, the memory and the disk.

A question the person cannot answer yet, such as the engine or the database, does not hold you up. Note it: it becomes
the topic of the first discovery (step 8).

## 3. Pick the parts

`python <skeleton>/bootstrap.py --list` prints the catalog. Only Project Harness always comes along: the script, the
rule `harness` and the skills `category-session`, `discovery-session`, `task-session` and `github`. Everything else is a
choice.

Start from the size and the kind of the project:

| Project | Propose |
|---|---|
| Small: one person, a few weeks, or a script | Nothing more, or one or two parts they would use, such as `reviewer` for code |
| Without code: texts, research, pictures | No `code` group. `stop-slop` and `cold-reader` if they write much, and the parts of the theme |
| Code for months, or several people | `core,code` and the groups of the theme |

The themes:

| Theme | Groups and parts |
|---|---|
| Any program | `core,code` |
| Web app, or any program with an interface | `core,code,ui` |
| Server or API | `core,code` |
| Command-line tool, library, script | `core,code`, exclude `perf-reviewer` if speed does not matter |
| Game | `core,code,game`, and `lua` or `c` for those languages |
| Anything built in an engine with an editor | add `engine` |
| Models, textures, icons | include `modeler` |
| Research, reports, a wiki | `research`, include `scout,stop-slop` |

`--groups` takes groups, `--include` and `--exclude` single parts; without them only the harness is copied. Leave out
what the project has no use for: each rule is read in every session, and more can be brought over later. If the person
asked for something the catalog lacks, note it for step 5.

Run the script with `--dry-run`:

```bash
python <skeleton>/bootstrap.py . --name "Shop" --summary "Online shop for used books" \
  --domains "account=Sign-in and profile;cart=Cart and checkout" \
  --groups core,code,ui --exclude perf-reviewer --checks "npm test" --language English --dry-run
```

It names collisions and prints the parts with everything they require, the new files, the files that get lines, and
those it keeps. If the project has a CLAUDE.md or other rules, read them beside `<skeleton>/catalog/rules/harness.md`
now and look for what contradicts it. Typical cases:

| The project says | Here |
|---|---|
| Commit everything with `git add -A` or `git commit -a` | Paths are named, because several sessions share a checkout. A hook refuses the rest |
| Skip hooks with `--no-verify`, or force push | A hook refuses it |
| Build features on the main branch | A feature is a task with a branch of its own. Other categories commit on the main branch |
| Tasks in `TODO.md` or an issue file, one file per plan | `project/tasks/` and `project/issues/`, through the harness |
| Work in the background moves into a worktree of its own (`worktree.bgIsolation`) | The setting is `none`: a task gets its worktree from the harness, all other categories work in the main checkout |
| Write each change into a changelog or a session log | Git and the Result of a task hold it. A changelog for users may stay |

Show the person:

- the parts, with a reason for each one they might not expect;
- the domains, categories and check commands;
- which of their files get lines, and what you will merge by hand;
- **each of their rules you want to remove or change, word for word**, with the reason;
- that git hooks are installed: they check each commit and push, also those made outside Claude. A file with an `ADAPT:`
  marker cannot be committed, and nothing can be pushed by hand while one is left;
- what `.claude/settings.json` gets beside the Claude Code hooks:
  - `worktree.bgIsolation: "none"`: every background session of Claude Code in this project then edits the main checkout
    directly, unless it was started in a worktree;
  - a permission to run `python harness` without asking each time;
  - `idleCompaction: false`: the desktop app then does not compress a session that sits idle. The terminal may not know
    this setting;
- that in the desktop app you start a session for each category at the end;
- that the session of a category will start numbered sessions without asking again, in the terminal as background
  sessions;
- if the project is on GitHub or another server: that everything committed on the main branch is sent there by itself,
  finished tasks as well as plans, issues and discovery documents. In a public repository everybody can read them. The
  script switches this on when the repository has a remote named `origin`; `"push": false` in `harness.json` switches it
  off. Nothing is sent to a remote with another name.

**Wait for a yes.** If they want to keep a rule that contradicts the harness, ask which of the two should hold.

## 4. Run it

Run the same command without `--dry-run`. The script overwrites no file. It makes a commit only in a repository that had
none.

Then work through its list "to do by hand". For an existing CLAUDE.md: keep what is about the project, add the printed
paragraph and tables, and remove the rules the person agreed to remove, no others.

The script installs the hooks `pre-commit` and `pre-push` in `.git/hooks`. Git does not copy them with a clone: whoever
clones the project later runs `python harness install-git-hook` there, and Claude is told so when a session starts
without them.

Outside the project the harness keeps two things in `~/.harness`: the list of projects for the dashboard and the port it
runs on. The first session in the project or `python harness serve` adds the project to the list; the script itself does
not.

## 5. Make the parts fit

1. `python harness check` lists every `ADAPT:` marker. Fill each from the project and the person's answers, and delete
   the marker. Do not guess. What you do not know falls into two cases:
   - The project will need the answer: write "Not decided: <what>". An agent then asks instead of assuming.
   - The line has no meaning here, such as screen sizes for a command-line tool or budgets nobody set: delete it.

2. The script ends with a list "examples to rewrite for this project". Go through it. The other examples are neutral and
   can stay.
3. Write a skill, an agent or a rule of the project's own where the catalog has none and the person asked for it, or
   where the project has a procedure that sessions will repeat. A skill is a procedure, an agent is a role, a rule
   always applies. Add its row to CLAUDE.md. `python harness check` checks the skill.
4. A project without agents or skills of its own is complete, too. Do not add parts to fill a table.
5. For an existing project, offer to file the first knowledge pages from its documents and code:
   `python harness kb new --help`. State only what you have read. This may also become the first task.

## 6. Check and commit

1. Run `python harness check` until it reports no errors.
2. Show the changes and commit them on the main branch. Files that were never in git may hold secrets: check before you
   add them.

## 7. GitHub

Skip this if the person does not want it. The skill `github` in the project describes each step. If the project is not
on GitHub yet, ask whether to put it there now. The person decides between public and private, and creates the empty
repository or lets you do it.

## 8. Start the sessions and stop

1. If you cloned the skeleton in step 1, delete that clone. A folder the person named stays.
2. **In the desktop app**, where you have the tool `start_session`: start the category sessions now, as the section
   "Create the categories" of the skill `category-session` says. Do not leave this to the person. Commit first (step 6),
   because the hooks of Claude Code have to be in place. If the app refuses, because this turn was not begun by the
   person, show each session as a suggested task and say that each card needs a click.

   In the terminal a category needs no session. The person opens a new session in the project folder and says the
   sentences below there.
3. Give the person **one sentence** to write, and where:
   - tasks are planned: "Take the next task" in the session Tasks, or "Take the tasks one after another until none is
     left" if they want to leave the computer alone;
   - nothing is planned yet: "Start a discovery about ..." in the session Discovery. Fill in the topic, a decision that was
     left open in step 2 first. Its ideas become tasks.
4. Tell them briefly what else helps:
   - `python harness serve` opens the dashboard in the browser, and `project/MASTER.md` is the overview: what is planned,
     in progress, blocked and done.
   - A task is what one session finishes: a result to try, not a tiny step and not a whole feature. They try the result,
     and the session is closed. What matters is in files.
   - For questions about the project as a whole they open a new session in the project folder, the main session. In the
     desktop app it also passes any request on to the right category, where a card waits for a click. It should
     not be this one. Claude Code runs no hooks in a session that began in a folder without `.claude/`, so the harness
     neither checks nor knows this session. Where the folder was there, it still missed the brief at the start.
5. Stop. Start no task and no discovery yourself.

More parts later: `python <skeleton>/bootstrap.py . --add <parts or groups>`. A newer harness:
`python harness upgrade --from <skeleton>`.
