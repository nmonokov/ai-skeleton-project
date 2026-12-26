---
name: new-project
description: "Starts a new project from this skeleton, or brings its harness, skills, agents and rules into an existing one. Use when the owner says «новый проект», \"new project\", \"start a project\", \"bootstrap\", or names something they want to begin building, writing or researching from this repository."
---

# New project

The owner has opened the skeleton instead of their project. Follow [ADOPT.md](../../../ADOPT.md) with four differences:

- The skeleton is this folder. Skip the clone.
- Ask for the folder of the project, unless the owner named it. A new project gets its own folder outside this one. Pass
  that folder to `bootstrap.py` instead of `.`, and run every `python harness` command inside it.
- Write nothing into the skeleton.
- In step 8 pass the folder of the project to `start_session` as `cwd`, or the category sessions would open in the
  skeleton. The app may ask the owner to trust that folder. If it does not start them there, tell the owner to open the
  project folder in a new session and write "create the categories".
