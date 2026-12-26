# Engine and Editor

For a project built in an engine with an editor of its own, such as Unity, Unreal or Godot.

<!-- ADAPT: the folder of the engine's project in this repository, the engine and its exact version, the command that runs the
editor without a window, and how many editors this computer carries at once. For example: "`game/`, Godot 4.5,
`godot --headless --path game`, two" -->

## One editor for one checkout

- An editor holds the project folder it has open. A second one on the same folder is refused or damages the import cache.
- The editor the owner has open belongs to the owner. Never close it, restart it or stop its process. If it is in the
  way, say so and wait.
- Close only an editor you started yourself, by its process ID, and before the worktree is removed.
- While the owner's editor is open on the main checkout, a changed file is imported there at once, and unsaved scenes
  can clash with it. Tell the owner before you change scenes or assets there.

## Tasks side by side

- Each task has its own worktree, so each needs its own editor, started without a window. A tool that talks to "the open
  editor" reaches the owner's: check which folder it answers for before you change anything through it.
- Every worktree holds all assets and an import cache of its own, and every editor takes gigabytes of memory. Before you
  start a task beside another, look at free disk space and memory. When in doubt, run one after the other.
- Two tasks do not change the same scene, prefab or other file that git cannot merge. Name such files in `touches`.

## The import cache

- The engine builds it from the assets (`Library/` in Unity, `DerivedDataCache/` and `Intermediate/` in Unreal, `.godot/`
  in Godot). It is large, slow to build and never in git. The small files an engine writes beside each asset, such as
  `.meta` or `.import`, do belong in git.
- The first start in a new worktree imports everything and can take many minutes. Run it in the background and do not
  take it for a hang. Look into the log of the editor before you stop it.
- Never delete the cache to try something out. Never share one cache between two open editors.

## Paths on Windows

Many programs still fail at paths over 260 characters, and caches nest deep. Keep the repository close to the root of the
drive, and worktrees in a short folder. `git config core.longpaths true` helps git alone, not the engine.
