Please add a "Live log" page to this app, opened with a button in the header next to Machines.

It shows the messages of our machines as they come in, the newest at the bottom, with time, machine, level and text. New
messages come from the server once a second, docs/api.md describes how. The page stays open on a screen in the hall for
days, so it keeps the last 2,000 messages.

Above the list there are a search box for the text and a choice of the level (all, info, warning, error). A click on a
message pins it: pinned messages are also shown in a list at the top, where another click removes them.

No new dependencies, `npm run build` has to pass.
