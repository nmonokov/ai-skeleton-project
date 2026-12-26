import { renderInline, renderMarkdown } from "./markdown.js";

const SNAPSHOT_MS = 3000;
const SLOW_MS = 10000;
const TABS_MS = 5000;
// A session that ends without saying so stays "active"; after this long it is shown as silent.
const SILENT_MS = 12 * 3600 * 1000;
const CARDS_SHOWN = 8;
const SESSIONS_SHOWN = 10;

const STATUSES = [
  ["planned", "Planned", "Nothing planned. A discovery session cuts tasks from its documents."],
  ["in-progress", "In progress", "No task is being worked on."],
  ["blocked", "Blocked", "Nothing is blocked."],
  ["completed", "Completed", "No task is finished yet."],
  ["canceled", "Canceled", "No task was canceled."],
];
const SEVERITIES = [
  ["blocking", "Blocking", "critical", "◆"],
  ["severe", "Severe", "serious", "▲"],
  ["minor", "Minor", "warning", "●"],
  ["backlog", "Backlog", "muted", "○"],
];
const SECTIONS = [
  ["overview", "Overview", overview],
  ["tasks", "Tasks", tasks],
  ["sessions", "Sessions", sessions],
  ["discovery", "Discovery", discovery],
  ["knowledge", "Knowledge", knowledge],
  ["issues", "Issues", issues],
  ["agents", "Agents", agents],
  ["git", "Git", git],
  ["problems", "Problems", problems],
];

// Sections whose entries are documents. Each has a view of its own: the list on the left, the open document beside it.
// `groups` gives [key, label, items, open]; an item is {ref, id, title, note}.
const LIBRARIES = {
  tasks: { one: "task", groups: ({ tasks: all }) => ["in-progress", "blocked", "planned", "completed", "canceled"].map((status) => [
    status, STATUSES.find(([name]) => name === status)[1], list(all).filter((task) => task.status === status)
      .sort(status === "completed" || status === "canceled" ? newest("finished") : (a, b) => natural(a.id, b.id))
      .map((task) => ({ ref: task.id, id: task.id, title: task.title, note: task.domain })), status !== "canceled"]) },
  discovery: { one: "document", groups: ({ discovery: all }) => [...groupBy([...list(all)].sort((a, b) =>
    natural(a.category, b.category) || natural(a.title, b.title)), (item) => item.category || "No category")].map(([name, items]) => [
    name, name, items.map((item) => ({ ref: `document:${item.slug}`, title: item.title, note: item.status })), true]) },
  knowledge: { one: "page", groups: ({ knowledge: all }) => [...groupBy([...list(all)].sort((a, b) =>
    natural(a.domain, b.domain) || natural(a.title, b.title)), (page) => page.domain || "No domain")].map(([name, items]) => [
    name, name, items.map((page) => ({ ref: `page:${page.slug}`, title: page.title })), true]) },
  issues: { one: "issue", groups: ({ issues: all }) => {
    const entry = (issue) => ({ ref: issue.id, id: issue.id, title: issue.title, note: issue.domain });
    const open = list(all).filter((issue) => issue.status !== "closed");
    const closed = list(all).filter((issue) => issue.status === "closed").sort(newest("closed"));
    const names = SEVERITIES.map(([name]) => name);
    return [...SEVERITIES.map(([name, label]) => [name, label, open.filter((issue) =>
      (names.includes(issue.severity) ? issue.severity : "backlog") === name).map(entry), true]),
    ["closed", "Closed", closed.map(entry), false]];
  } },
};

const byId = (id) => document.getElementById(id);
// Everything about the open project. Another project gets a new object, so a late answer cannot land in it.
const blank = (project) => ({ project, snapshot: null, git: null, stats: null, error: null, document: null, opener: null,
  view: null, full: false, scroll: 0, texts: {}, rendered: 0, category: null, abort: new AbortController() });
let state = blank(null);
const chosenCategories = new Map(); // By project: the category the owner opened. The address keeps it over a reload.
let known = null; // The projects of this computer; null until the server has named them.

// DOM building. Text always becomes a text node.

function h(name, attributes, ...children) {
  const node = document.createElement(name);
  for (const [key, value] of Object.entries(attributes ?? {})) {
    if (value === null || value === undefined || value === false) continue;
    if (key === "width") node.style.width = value;
    else node.setAttribute(key, value === true ? "" : value);
  }
  node.append(...children.flat(Infinity).filter((child) => child !== null && child !== undefined && child !== false));
  return node;
}

// Makes `old` look like `fresh` while keeping its nodes, and with them focus, scroll, selection and open folds.
function morph(old, fresh) {
  for (const { name } of [...old.attributes]) {
    if (!fresh.hasAttribute(name) && name !== "open" && name !== "style") old.removeAttribute(name);
  }
  for (const { name, value } of fresh.attributes) {
    if (name !== "open" && name !== "style" && old.getAttribute(name) !== value) old.setAttribute(name, value);
  }
  if (old.style.cssText !== fresh.style.cssText) old.style.cssText = fresh.style.cssText;
  morphChildren(old, [...fresh.childNodes]);
}

function morphChildren(old, fresh) {
  const keyOf = (node) => node.dataset?.key;
  const wanted = new Set(fresh.map(keyOf).filter(Boolean));
  const keyed = new Map();
  for (const node of [...old.childNodes]) {
    const key = keyOf(node);
    if (key && !wanted.has(key)) node.remove();
    else if (key) keyed.set(key, node);
  }
  let cursor = old.firstChild;
  for (const node of fresh) {
    const key = keyOf(node);
    let match = key ? keyed.get(key) : cursor && !keyOf(cursor) ? cursor : null;
    if (match && match.nodeName !== node.nodeName) match = null;
    if (!match) {
      old.insertBefore(node, cursor);
      continue;
    }
    if (match === cursor) cursor = cursor.nextSibling;
    else old.insertBefore(match, cursor);
    if (match.nodeType !== Node.ELEMENT_NODE) {
      if (match.data !== node.data) match.data = node.data;
    } else {
      morph(match, node);
    }
  }
  while (cursor) {
    const next = cursor.nextSibling;
    cursor.remove();
    cursor = next;
  }
}

function update(target, ...children) {
  const focused = document.activeElement;
  morphChildren(target, children.flat(Infinity).filter(Boolean));
  if (focused !== document.activeElement && focused?.isConnected) focused.focus({ preventScroll: true });
}

// Formatting

const compact = new Intl.NumberFormat("en", { notation: "compact", maximumFractionDigits: 1 });
const NO_DATA = "no data";
const number = (value) => (value === null || value === undefined ? NO_DATA : compact.format(value));
const plural = (count, word) => `${count} ${word}${count === 1 ? "" : "s"}`;

function duration(seconds) {
  if (seconds === null || seconds === undefined) return NO_DATA;
  const minutes = Math.round(seconds / 60);
  if (minutes < 60) return `${minutes} min`;
  return `${Math.floor(minutes / 60)} h ${String(minutes % 60).padStart(2, "0")} min`;
}

const isDateOnly = (value) => /^\d{4}-\d\d-\d\d$/.test(value);

function when(value) {
  const date = value ? new Date(isDateOnly(value) ? `${value}T00:00` : value) : null;
  if (!date || Number.isNaN(date.getTime())) return h("span", { class: "quiet" }, value || "–");
  const seconds = (Date.now() - date) / 1000;
  const day = date.toLocaleDateString("en-GB", { day: "numeric", month: "short",
    year: date.getFullYear() === new Date().getFullYear() ? undefined : "numeric" });
  const text = isDateOnly(value) || seconds > 7 * 86400 || seconds < -60 ? day
    : seconds < 60 ? "just now"
    : seconds < 3600 ? `${Math.floor(seconds / 60)} min ago`
    : seconds < 86400 ? `${Math.floor(seconds / 3600)} h ago`
    : `${plural(Math.floor(seconds / 86400), "day")} ago`;
  const full = isDateOnly(value) ? value : date.toLocaleString("en-GB");
  return h("time", { datetime: value, title: full }, text);
}

const collator = new Intl.Collator("en", { numeric: true });
const natural = (a, b) => collator.compare(a ?? "", b ?? "");
const newest = (key) => (a, b) => String(b[key] ?? "").localeCompare(String(a[key] ?? ""));
const list = (value) => (Array.isArray(value) ? value : value ? [value] : []);

function groupBy(items, key) {
  const groups = new Map();
  for (const item of items) {
    const name = key(item);
    if (!groups.has(name)) groups.set(name, []);
    groups.get(name).push(item);
  }
  return groups;
}

// References: "T-0012", "I-0003", "page:account/mfa", "document:ideas/trade", "path:docs/plan.md"

// The part of the address behind "#" says what is open:
//   #open=T-0012             the dashboard with the task at the side
//   #open=T-0012&full=1      the same task in a window over the dashboard
//   #view=tasks&open=T-0012  the list of all tasks with this one beside it
const hashOf = (ref) => `#open=${encodeURIComponent(ref)}`;
const inFull = (ref) => `${hashOf(ref)}&full=1`;
const inLibrary = (view, ref) => `#view=${view}${ref ? `&open=${encodeURIComponent(ref)}` : ""}`;

function place() {
  const parts = new URLSearchParams(location.hash.slice(1));
  const view = Object.hasOwn(LIBRARIES, parts.get("view") ?? "") ? parts.get("view") : null;
  return { view, ref: parts.get("open"), full: !view && parts.has("full") };
}

// The list a document belongs to; a file outside of all lists opens beside the present one.
const libraryOf = (ref) => (/^T-/.test(ref) ? "tasks" : /^I-/.test(ref) ? "issues" : ref.startsWith("page:") ? "knowledge"
  : ref.startsWith("document:") ? "discovery" : state.view);

function resolve(ref) {
  const data = state.snapshot ?? {};
  const [, kind, name] = /^(page|document|path):(.*)$/s.exec(ref) ?? [];
  if (kind === "path") return { path: name, title: name };
  const items = kind === "page" ? data.knowledge : kind === "document" ? data.discovery
    : ref.startsWith("I-") ? data.issues : data.tasks;
  const item = list(items).find((entry) => (kind ? entry.slug === name : entry.id === ref));
  return item ? { path: item.path, title: item.title, id: item.id } : null;
}

function link(kind, target) {
  let ref = target;
  if (kind === "page") {
    const name = target.split("#")[0].trim().replace(/\.md$/, "");
    ref = /^discovery\/[^/]+\/[^/]+$/.test(name) ? `document:${name.slice("discovery/".length)}` : `page:${name}`;
  }
  if (kind === "path") {
    const path = relativePath(target);
    if (!path) return null;
    ref = `path:${path}`;
  }
  const found = resolve(ref);
  return found && { href: hashOf(ref), title: found.title };
}

function relativePath(target) {
  const clean = target.split("#")[0];
  if (!clean.endsWith(".md") || /^[a-z]+:|^\//i.test(clean)) return null;
  const parts = (state.document?.path ?? "").split("/").slice(0, -1);
  for (const part of decode(clean).split("/")) {
    if (part === "..") {
      if (!parts.length) return null;
      parts.pop();
    } else if (part && part !== ".") {
      parts.push(part);
    }
  }
  return parts.join("/");
}

function decode(text) {
  try {
    return decodeURIComponent(text);
  } catch {
    return text;
  }
}

function open(ref, text, className) {
  return h("a", { href: hashOf(ref), class: className }, text);
}

function idLink(id) {
  const found = resolve(id);
  return found ? h("a", { href: hashOf(id), class: "id", title: found.title }, id)
    : h("span", { class: "id missing", title: "Not found in this project" }, id);
}

const idLinks = (ids) => list(ids).map((id, index) => [index ? ", " : null, idLink(id)]);

// Shared pieces

const empty = (text) => h("p", { class: "empty" }, text);
const icon = (glyph, tone) => h("span", { class: `icon ${tone}`, "aria-hidden": "true" }, glyph);
const chip = (text) => h("span", { class: "chip" }, text);
const tag = (value) => (value ? h("span", { class: "quiet" }, value) : null);

function table(headings, rows, className = "") {
  return h("div", { class: "scroll" }, h("table", { class: className },
    h("thead", null, h("tr", null, headings.map((heading) => h("th", {
      scope: "col", class: heading.startsWith("#") ? "number" : null }, heading.replace(/^#/, ""))))),
    h("tbody", null, rows)));
}

function row(key, cells) {
  return h("tr", { "data-key": key }, cells.map((cell) =>
    (cell instanceof Node && cell.nodeName === "TD" ? cell : h("td", null, cell))));
}

const cell = (text, className = "number") => h("td", { class: text === NO_DATA ? `${className} quiet` : className }, text);

function fold(key, label, content, isOpen = false) {
  return h("details", { "data-key": key, open: isOpen }, h("summary", null, label), content);
}

// Sections

function overview({ snapshot, stats }) {
  const all = list(snapshot.tasks);
  const counted = all.filter((task) => task.status !== "canceled");
  const count = (status) => all.filter((task) => task.status === status).length;
  const openIssues = list(snapshot.issues).filter((issue) => issue.status === "open");
  const blocking = openIssues.filter((issue) => issue.severity === "blocking").length;
  const live = list(snapshot.sessions).filter(isLive);
  const conflicts = overlaps(live).size;
  const errors = list(snapshot.problems).filter((problem) => problem.level === "error").length;
  const found = list(snapshot.problems).length;
  const isNew = !all.length && !list(snapshot.issues).length && !list(snapshot.knowledge).length
    && !list(snapshot.discovery).length;
  const tokens = stats?.pending ? "…" : number(stats?.totals?.tokens?.output);
  return [
    isNew && h("div", { class: "welcome" },
      h("h3", null, "This project is new"),
      h("p", null, "Discovery sessions write documents and cut them into tasks. Both appear here as "
        + "soon as they exist; the page refreshes itself.")),
    h("div", { class: "tiles" },
      tile("tasks", "Tasks completed", String(count("completed")), counted.length ? `of ${counted.length}` : "no tasks yet"),
      tile("tasks", "In progress", String(count("in-progress")), count("blocked") ? [icon("▲", "serious"),
        `${count("blocked")} blocked`] : "none blocked"),
      tile("issues", "Open issues", String(openIssues.length), blocking ? [icon("◆", "critical"),
        `${blocking} blocking`] : "none blocking"),
      tile("sessions", "Live sessions", String(live.length), conflicts ? `${plural(conflicts, "file")} edited by two`
        : "no file edited by two"),
      tile("agents", "Output tokens", tokens, stats?.available ? plural(stats.totals.agent_runs, "agent run")
        : stats?.pending ? "" : "no transcripts"),
      tile("problems", "Validation", found ? String(found) : "OK", errors ? [icon("◆", "critical"),
        plural(errors, "error")] : found ? "warnings only" : "no problems")),
    h("div", { class: "columns" },
      meters("Completed tasks by milestone", milestones(counted), "Tasks with a milestone show their progress here."),
      meters("Completed tasks by domain", domains(snapshot, counted), "No domains are registered in harness.json.")),
  ];
}

function tile(section, label, value, note) {
  return h("button", { class: "tile", type: "button", "data-section": section },
    h("span", { class: "tile-label" }, label), h("span", { class: "tile-value" }, value),
    h("span", { class: "tile-note" }, note));
}

function milestones(counted) {
  const named = counted.filter((task) => task.milestone);
  if (!named.length) return [];
  const groups = [...groupBy(named, (task) => task.milestone)];
  const rest = counted.filter((task) => !task.milestone);
  return rest.length ? [...groups, ["No milestone", rest]] : groups;
}

function domains(snapshot, counted) {
  const groups = groupBy(counted, (task) => task.domain || "No domain");
  const names = [...new Set([...Object.keys(snapshot.domains ?? {}), ...groups.keys()])];
  return names.map((name) => [name, groups.get(name) ?? []]);
}

function meters(title, groups, none) {
  return h("div", { class: "card" }, h("h3", null, title), groups.length ? h("ul", { class: "meters" },
    groups.map(([name, items]) => {
      const done = items.filter((task) => task.status === "completed").length;
      const detail = STATUSES.map(([status, label]) => [label, items.filter((task) => task.status === status).length])
        .filter(([, total]) => total).map(([label, total]) => `${total} ${label.toLowerCase()}`).join("\n");
      return h("li", { "data-key": name, tabindex: "0", "data-tip": detail || "No tasks yet", "data-tip-title": name },
        h("span", { class: "meter-name" }, name),
        meter(items.length ? done / items.length : 0),
        h("span", { class: "meter-figure" }, items.length ? `${done} of ${items.length}` : "no tasks"));
    })) : empty(none));
}

function meter(share, tone = "") {
  const width = `${Math.max(0, Math.min(1, share)) * 100}%`;
  return h("span", { class: `meter ${tone}`, "aria-hidden": "true" }, share > 0 && h("span", { width }));
}

function tasks({ snapshot }) {
  const groups = groupBy(list(snapshot.tasks), (task) => task.status);
  return h("div", { class: "board" }, STATUSES.map(([status, label, none]) => {
    const items = (groups.get(status) ?? []).sort(status === "completed" || status === "canceled"
      ? newest("finished") : (a, b) => natural(a.id, b.id));
    const cards = items.map(card);
    return h("div", { class: "column", "data-key": status },
      h("h3", null, label, h("span", { class: "count" }, String(items.length))),
      items.length ? cards.slice(0, CARDS_SHOWN) : empty(none),
      cards.length > CARDS_SHOWN && fold("more", `${cards.length - CARDS_SHOWN} more`, cards.slice(CARDS_SHOWN)));
  }));
}

function card(task) {
  const waiting = list(task.depends_on).filter((id) => list(state.snapshot.tasks)
    .find((other) => other.id === id)?.status !== "completed");
  const active = task.status === "in-progress" || task.status === "blocked";
  return h("article", { class: "task", "data-key": task.id },
    h("p", { class: "task-top" }, h("span", { class: "id" }, task.id), h("span", { class: "quiet" }, task.domain)),
    h("h4", null, open(task.id, task.title, "cover")),
    active && task.steps_total > 0 && h("p", { class: "steps" }, meter(task.steps_done / task.steps_total),
      `${task.steps_done} of ${task.steps_total} steps`),
    task.status === "planned" && waiting.length > 0 && h("p", { class: "quiet" }, "Waits for ", idLinks(waiting)),
    task.status === "blocked" && waiting.length > 0 && h("p", { class: "quiet" }, "Needs ", idLinks(waiting)),
    list(task.fixes).length > 0 && h("p", { class: "quiet" }, "Fixes ", idLinks(task.fixes)),
    h("p", { class: "quiet" }, [task.kind !== "feature" && task.kind, task.milestone].filter(Boolean).join(" · "),
      task.finished && [task.kind !== "feature" || task.milestone ? " · " : null, when(task.finished)]));
}

function issues({ snapshot }) {
  const all = list(snapshot.issues);
  if (!all.length) return empty("No issues. A problem is fixed in the task that finds it; only what cannot be is filed here.");
  const closed = all.filter((issue) => issue.status === "closed").sort(newest("closed"));
  const known = new Set(SEVERITIES.map(([name]) => name));
  const groups = groupBy(all.filter((issue) => issue.status !== "closed"),
    (issue) => (known.has(issue.severity) ? issue.severity : "backlog"));
  const line = (issue) => row(issue.id, [open(issue.id, issue.id, "id"), open(issue.id, issue.title), tag(issue.domain),
    issue.found_in ? idLink(issue.found_in) : "–", when(issue.status === "closed" ? issue.closed : issue.created)]);
  return [
    table(["ID", "Issue", "Domain", "Found in", "Filed"], SEVERITIES.map(([name, label, tone, glyph]) => {
      const items = groups.get(name) ?? [];
      return [h("tr", { "data-key": name }, h("th", { colspan: "5", scope: "colgroup", class: "severity" },
        icon(glyph, tone), label, h("span", { class: "count" }, String(items.length)))), items.map(line)];
    }).flat(), "issues"),
    closed.length > 0 && fold("closed", `${closed.length} closed`,
      table(["ID", "Issue", "Domain", "Found in", "Closed"], closed.map(line), "issues")),
  ];
}

const isRunning = (session) => session.state === "active" || session.state === "opened";
const isLive = (session) => isRunning(session) && Date.now() - new Date(session.last_seen) < SILENT_MS;

// File edited by more than one live task -> the sessions that edited it. Sessions of one task share a worktree.
function overlaps(live) {
  const editors = new Map();
  for (const session of live) {
    for (const file of list(session.files)) {
      const path = typeof file === "string" ? file : file.path;
      editors.set(path, [...(editors.get(path) ?? []), session]);
    }
  }
  return new Map([...editors].filter(([, found]) => new Set(found.map((s) => s.task || s.title)).size > 1));
}

// One row of tabs. `items` are {id, key, selected, panel, title, href, content}.
function tabs(items) {
  const reachable = items.find((item) => item.selected) ?? items[0]; // One stop for Tab; arrows move inside the row.
  return items.map((item) => h("a", { role: "tab", id: item.id, "data-key": item.key, href: item.href,
    title: item.title, "aria-selected": String(item.selected), "aria-controls": item.panel,
    tabindex: item === reachable ? "0" : "-1" }, item.content));
}

function sessions({ snapshot, stats }) {
  const all = list(snapshot.sessions);
  const categories = [...list(snapshot.categories)];
  const names = new Set(categories.map((category) => category.name));
  for (const { category } of all) {
    if (!names.has(category || "Other")) categories.push({ name: category || "Other", parent: null });
    names.add(category || "Other");
  }
  if (!categories.length) return empty("No categories are set up in harness.json.");
  const view = { all, categories, groups: groupBy(all, (session) => session.category || "Other"), limits: snapshot.context,
    shared: overlaps(all.filter(isLive)), usage: new Map(list(stats?.sessions).map((entry) => [entry.id, entry])) };
  const tops = topCategories(categories).map((below) => ({ name: below[0], names: below,
    own: below.flatMap((name) => view.groups.get(name) ?? []) }));
  const chosen = chosenCategory(tops);
  const idOf = (top) => `category-${tops.indexOf(top)}`;
  return [
    h("div", { class: "tabs categories", role: "tablist", "aria-label": "Categories" }, tabs(tops.map((top) => ({
      id: `${idOf(top)}-tab`, key: top.name, selected: top === chosen, panel: idOf(top), href: "#sessions",
      content: [top.name, h("span", { class: "count" }, String(top.own.length))] })))),
    tops.map((top) => h("div", { id: idOf(top), "data-key": `panel ${top.name}`, role: "tabpanel", class: "tree",
      "aria-labelledby": `${idOf(top)}-tab`, hidden: top !== chosen },
      top.own.length > 0 && h("div", { class: "session heading", "aria-hidden": "true" }, ["Session", "State", "Task",
        "Context used", "Output", "Active time", "Last seen"].map((text) => h("span", null, text))),
      categoryContent(top.name, top.names, 0, view))),
    messages(snapshot),
  ];
}

// The top-level categories, each as the list of its own name and the names below it. Every category is in exactly one.
function topCategories(categories) {
  const names = new Set(categories.map((category) => category.name));
  const seen = new Set();
  const collect = (name) => {
    if (seen.has(name)) return [];
    seen.add(name);
    const below = categories.filter((category) => category.parent === name);
    return [name, ...below.flatMap((category) => collect(category.name))];
  };
  const roots = categories.filter((category) => !names.has(category.parent)).map((category) => collect(category.name));
  // Categories that name each other as parents have no root.
  return [...roots, ...categories.map((category) => collect(category.name))].filter((found) => found.length);
}

// The owner's choice, else the first category with live sessions. The first answer stays, so that the page does not jump.
function chosenCategory(tops) {
  state.category ??= chosenCategories.get(state.project)
    ?? (tops.find((top) => top.own.some(isLive)) ?? tops.find((top) => top.own.length))?.name ?? null;
  return tops.find((top) => top.name === state.category) ?? tops[0];
}

function chooseCategory(name) {
  state.category = name;
  chosenCategories.set(state.project, name);
  history.replaceState(null, "", addressOf(state.project) + location.hash);
  render();
}

function categoryContent(name, names, depth, view) {
  const own = [...(view.groups.get(name) ?? [])];
  const isTasks = view.categories.find((category) => category.name === name).kind === "implementation";
  own.sort((a, b) => (isTasks ? natural(a.title, b.title) : natural(a.started, b.started)));
  const lines = own.map((session) => sessionLine(session, depth, view.usage.get(session.claude_session_id), view));
  const older = lines.length - SESSIONS_SHOWN;
  const below = view.categories.filter((category) => category.parent === name && names.includes(category.name)
    && category.name !== names[0]);
  return [
    older > 0 && fold("older", plural(older, "older session"), lines.slice(0, older)),
    older > 0 ? lines.slice(older) : lines,
    !own.length && !below.length && h("p", { class: `empty depth-${Math.min(depth, 4)}` }, "No sessions yet."),
    below.map((category) => h("details", {
      class: `category depth-${Math.min(depth, 4)}`, "data-key": category.name, open: true },
      h("summary", null, category.name, h("span", { class: "count" }, String((view.groups.get(category.name) ?? []).length))),
      categoryContent(category.name, names.filter((other) => other !== name), depth + 1, view))),
  ];
}

function sessionLine(session, depth, usage, { shared, limits }) {
  const share = typeof session.context_share === "number" ? session.context_share : null;
  const live = isLive(session);
  const stops = session.number != null; // The main session and those of a category are compacted and go on.
  const tone = !live || !stops || share < limits.warn_share ? "" : share < limits.handoff_share ? "warning" : "critical";
  const conflicts = [...shared].filter(([, editors]) => editors.includes(session));
  const label = (name, content) => h("span", { "data-label": name }, content);
  const total = usage ? add(usage.tokens?.output, usage.agent_tokens?.output) : null;
  return h("div", { class: live ? "session" : "session past", "data-key": session.claude_session_id || session.title },
    h("div", { class: `session-title depth-${Math.min(depth, 4)}` }, session.title,
      session.branch && session.task && h("span", { class: "branch" }, session.branch),
      conflicts.length > 0 && fold("shared", `${plural(conflicts.length, "file")} also edited by another session`,
        h("ul", { class: "files" }, conflicts.map(([file, editors]) => h("li", null, h("code", null, file), " ",
          editors.filter((other) => other !== session && (!other.task || other.task !== session.task))
            .map((other) => other.title).join(", ")))))),
    label("State", [h("span", { class: live ? "dot live" : "dot", "aria-hidden": "true" }),
      isRunning(session) && !live ? "silent" : session.state || "unknown"]),
    label("Task", session.task ? idLink(session.task) : "–"),
    label("Context used", share === null ? h("span", { class: "quiet" }, NO_DATA) : [meter(share, tone),
      h("span", { class: "share" }, `${Math.round(share * 100)}%`),
      live && stops && share >= limits.warn_share && h("span", { class: "limit" }, share >= limits.handoff_share ? "hand off" : "near limit")]),
    label("Output", h("span", { class: total === null ? "quiet" : null }, number(total))),
    label("Active time", h("span", { class: usage?.seconds == null ? "quiet" : null }, duration(usage?.seconds))),
    label("Last seen", when(session.last_seen)));
}

const add = (...values) => {
  const known = values.filter((value) => typeof value === "number");
  return known.length ? known.reduce((sum, value) => sum + value, 0) : null;
};

function messages(snapshot) {
  const all = list(snapshot.messages);
  if (!all.length) return null;
  return fold("messages", plural(all.length, "message") + " between sessions", h("ul", { class: "plain" },
    all.map((message) => {
      if (typeof message === "string") return h("li", null, message);
      const to = list(message.to).join(", ");
      return h("li", null, h("strong", null, [message.from, to].filter(Boolean).join(" → ")), " ",
        renderInline(message.text ?? message.message ?? "", link), " ", when(message.created ?? message.sent ?? message.at));
    })));
}

function agents({ snapshot, stats }) {
  if (!stats || stats.pending) return empty("Reading the transcripts…");
  if (stats.error) return empty(`No data. ${stats.error}`);
  if (!stats.available) return empty("No data. There are no Claude Code transcripts for this project on this computer.");
  const known = new Set(list(snapshot.sessions).map((session) => session.claude_session_id));
  const others = list(stats.sessions).filter((session) => !known.has(session.id));
  const rows = list(stats.agents);
  const headings = ["#Runs", "#Output", "#Input", "#Cache read", "#Active time", "#Per run"];
  const cells = (runs, tokens, seconds) => [cell(String(runs)), cell(number(tokens?.output)),
    cell(number(add(tokens?.input, tokens?.cache_write))), cell(number(tokens?.cache_read)), cell(duration(seconds)),
    cell(runs && seconds != null ? duration(seconds / runs) : "–")];
  return [
    rows.length ? table(["Agent", ...headings, "Model", "Last run"], [
      ...rows.map((agent) => row(agent.type, [
        h("td", null, agent.type, agent.no_data_runs > 0 && h("span", { class: "quiet" },
          ` (${plural(agent.no_data_runs, "run")} without data)`)),
        ...cells(agent.runs, agent.tokens, agent.seconds), tag(list(agent.models).join(", ")), when(agent.last)])),
    ], "agents") : empty("No agent has run yet."),
    h("p", { class: "note" }, "Tokens and time come from Claude Code transcripts on this computer. Pauses longer than "
      + "15 minutes are not counted as active time.",
      stats.unreadable > 0 && ` ${plural(stats.unreadable, "transcript")} could not be read.`),
    others.length > 0 && fold("others", plural(others.length, "session") + " outside the categories",
      table(["Session", "#Agent runs", "#Output", "#Active time", "Last seen"], others.map((session) => row(session.id, [
        session.title || h("code", null, session.id.slice(0, 8)), cell(String(session.agent_runs)),
        cell(number(add(session.tokens?.output, session.agent_tokens?.output))), cell(duration(session.seconds)),
        when(session.last)])))),
  ];
}

// Versions of the harness before December 2026 named commits "T-0012: progress". The title of the task says more.
const BARE = /^([TI]-\d+): (progress|complete|merge|start|continue|blocked|unblocked|released|canceled|close)( \S+| on \S+)?$/;

function subjectOf(subject) {
  const [, id, what] = BARE.exec(subject) ?? [];
  const found = id && resolve(id);
  return found ? `${id} ${{ complete: "done", merge: "merged", start: "started", continue: "continued", close: "closed" }[what] ?? what}: ${
    found.title}` : subject;
}

// Commits with the same words one after another are one line.
function gathered(commits) {
  const lines = [];
  for (const commit of commits) {
    const subject = subjectOf(commit.subject);
    const last = lines.at(-1);
    if (last?.subject === subject && !list(commit.refs).length) last.times += 1;
    else lines.push({ ...commit, subject, times: 1 });
  }
  return lines;
}

function git({ git: view }) {
  if (!view || view.pending) return empty("Reading the repository…");
  if (view.error) return empty(`Git gave no answer: ${view.error}`);
  const free = list(view.branches).filter((branch) => !branch.worktree);
  return [
    h("h3", null, "Worktrees"),
    table(["Worktree", "Branch", "Task", "Against " + (view.main ?? "main"), "Uncommitted"],
      list(view.worktrees).map((tree) => row(tree.path, [
        h("td", { title: tree.path }, tree.name, tree.is_main && h("span", { class: "quiet" }, " main checkout")),
        h("code", null, tree.branch ?? `detached at ${tree.head}`), tree.task ? idLink(tree.task) : "–",
        distance(tree), uncommitted(tree)]))),
    free.length > 0 && [h("h3", null, "Branches without a worktree"),
      table(["Branch", "Task", "Against " + (view.main ?? "main"), "Last commit", "When"], free.map((branch) =>
        row(branch.name, [h("code", null, branch.name), branch.task ? idLink(branch.task) : "–", distance(branch),
          h("span", null, renderInline(subjectOf(branch.subject), link)), when(branch.date)])))],
    h("h3", null, "Recent commits"),
    list(view.commits).length ? h("ol", { class: "commits" }, gathered(view.commits).map((commit) =>
      h("li", { "data-key": commit.hash }, h("code", null, commit.hash),
        h("span", null, renderInline(commit.subject, link), commit.times > 1 && h("span", { class: "quiet" },
          ` ${commit.times} commits`), list(commit.refs).map((ref) => [" ", chip(ref)])),
        h("span", { class: "quiet" }, commit.author), h("span", { class: "quiet" }, when(commit.date)))))
      : empty("No commits yet."),
  ];
}

function distance({ ahead, behind, is_main: isMain, branch }) {
  if (ahead === null || ahead === undefined) return h("span", { class: "quiet" }, isMain || !branch ? "–" : NO_DATA);
  if (!ahead && !behind) return h("span", { class: "quiet" }, "even");
  return [ahead ? `${ahead} ahead` : null, behind ? `${behind} behind` : null].filter(Boolean).join(", ");
}

function uncommitted(tree) {
  if (tree.error) return h("span", { class: "quiet" }, tree.error);
  if (!tree.uncommitted_count) return h("span", { class: "quiet" }, "clean");
  const hidden = tree.uncommitted_count - tree.uncommitted.length;
  return fold("files", plural(tree.uncommitted_count, "file"), h("ul", { class: "files" },
    tree.uncommitted.map((file) => h("li", null, h("code", null, file.status.padEnd(2)), " ", file.path)),
    hidden > 0 && h("li", null, `and ${hidden} more`)));
}

function knowledge({ snapshot }) {
  const pages = groupBy(list(snapshot.knowledge), (page) => page.domain || "No domain");
  const names = [...new Set([...Object.keys(snapshot.domains ?? {}), ...pages.keys()])];
  if (!names.length) return empty("No domains are registered in harness.json, so there is no place for pages yet.");
  return h("div", { class: "domains" }, names.map((name) => {
    const own = (pages.get(name) ?? []).sort((a, b) => natural(a.title, b.title));
    return h("div", { class: "card", "data-key": name },
      h("h3", null, name, h("span", { class: "count" }, plural(own.length, "page"))),
      snapshot.domains?.[name] && h("p", { class: "quiet" }, snapshot.domains[name]),
      own.length ? h("ul", { class: "pages" }, own.map((page) => h("li", { "data-key": page.slug },
        open(`page:${page.slug}`, page.title), h("p", null, page.summary),
        list(page.owns).length > 0 && h("p", { class: "owns" }, h("span", { class: "quiet" }, "Owns "),
          list(page.owns).map((term) => [chip(term), " "]))))) : empty("No pages yet."));
  }));
}

function discovery({ snapshot }) {
  const all = list(snapshot.discovery);
  if (!all.length) return empty("No discovery documents yet. A discovery session writes the first one.");
  const order = ["draft", "refined", "absorbed"];
  const sorted = [...all].sort((a, b) => natural(a.category, b.category)
    || order.indexOf(a.status) - order.indexOf(b.status) || natural(a.title, b.title));
  return table(["Document", "Category", "Status", "Domain", "Tasks"], sorted.map((item) => row(item.slug, [
    h("td", null, open(`document:${item.slug}`, item.title), h("p", { class: "quiet" }, item.summary)),
    item.category, chip(item.status || "no status"), item.domain || "–", list(item.tasks).length ? idLinks(item.tasks) : "–",
  ])), "documents");
}

function problems({ snapshot }) {
  const all = list(snapshot.problems);
  if (!all.length) return h("p", { class: "empty" }, icon("●", "good"), "The project passes every check.");
  const sorted = [...all].sort((a, b) => natural(a.level, b.level) || natural(a.path, b.path));
  return h("ul", { class: "problems" }, sorted.map(({ level, path, message }) => h("li", null,
    level === "error" ? icon("◆", "critical") : icon("▲", "warning"),
    h("div", null, h("p", null, h("strong", null, level === "error" ? "Error" : "Warning"), " ",
      renderInline(message ?? "", link)),
      path && (path.endsWith(".md") ? open(`path:${path}`, path, "path") : h("span", { class: "path" }, path))))));
}

// The page

function render() {
  const { snapshot, error } = state;
  byId("alert").hidden = !error;
  if (error && byId("alert").textContent !== error) byId("alert").textContent = error;
  byId("freshness").textContent = !error ? (snapshot ? "Up to date" : "") : snapshot ? "Not up to date" : "";
  byId("nav").hidden = !snapshot;
  const name = snapshot?.name || known?.find((project) => project.id === state.project)?.name || "Projects";
  document.title = `${name} dashboard`;
  byId("title").textContent = `${name} dashboard`;
  document.body.classList.toggle("in-library", Boolean(snapshot && state.view));
  for (const button of byId("nav").children) {
    if (button.dataset.nav === state.view) button.setAttribute("aria-current", "page");
    else button.removeAttribute("aria-current");
  }
  if (snapshot && state.view) {
    update(byId("view"), library());
  } else if (snapshot) {
    update(byId("view"), SECTIONS.map(([id, title, view]) => h("section", { id, "data-key": id },
      h("h2", null, title), h("div", { class: "content" }, view(state)))));
  } else if (known && !known.length) {
    update(byId("view"), empty("No project uses the harness on this computer yet. A project appears here after its "
      + "first Claude Code session, or after python harness serve in its folder."));
  } else {
    update(byId("view"), error ? null : empty("Reading the project…"));
  }
}

const tabId = (project) => `project-${project}`;

function renderTabs() {
  update(byId("projects"), tabs(list(known).map((project) => ({
    id: tabId(project.id), key: project.id, selected: project.id === state.project, panel: "view", title: project.path,
    href: addressOf(project.id),
    content: [h("span", { class: "tab-name" }, project.name),
      project.marks.length > 0 && project.id !== state.project && h("span", { class: "tab-note" },
        project.marks.join(", "))] }))));
  if (byId("projects").querySelector("[aria-selected=true]")) byId("view").setAttribute("aria-labelledby", tabId(state.project));
  else byId("view").removeAttribute("aria-labelledby");
}

// The open document in two parts: what stands above it, and its text.
function documentTop(shown) {
  return h("div", null, shown.id && h("span", { class: "id" }, shown.id), h("h2", { tabindex: "-1" }, shown.title),
    h("p", { class: "path" }, shown.path, shown.worktree && ` in the worktree ${shown.worktree}`));
}

function documentText(shown) {
  return [shown.error ? empty(shown.error) : shown.text === null ? empty("Opening…") : renderMarkdown(shown.text, link),
    shown.truncated && empty("The file is longer than this page shows.")];
}

function library() {
  const { view, snapshot, document: shown } = state;
  const { one, groups } = LIBRARIES[view];
  const filled = groups(snapshot).filter(([, , items]) => items.length);
  const label = SECTIONS.find(([id]) => id === view)[1];
  return h("div", { class: shown ? "library opened" : "library", "data-key": `library ${view}` },
    h("nav", { class: "list", "aria-label": label }, h("h2", null, label),
      filled.length ? filled.map(([key, name, items, isOpen]) => fold(key,
        [name, h("span", { class: "count" }, String(items.length))],
        h("ul", null, items.map((item) => h("li", { "data-key": item.ref }, h("a", { href: inLibrary(view, item.ref),
          "aria-current": item.ref === shown?.ref ? "true" : null },
          (item.id || item.note) && h("span", { class: "list-top" }, item.id && h("span", { class: "id" }, item.id),
            h("span", { class: "quiet" }, item.note)), h("span", null, item.title))))),
        isOpen || items.some((item) => item.ref === shown?.ref))) : empty("Nothing here yet.")),
    shown ? h("article", { class: "page", "data-key": shown.ref }, h("div", { class: "sheet" },
      h("a", { class: "back", href: inLibrary(view) }, `All ${label.toLowerCase()}`),
      h("div", { class: "sheet-top" }, documentTop(shown)), documentText(shown)))
      : h("div", { class: "page", "data-key": "nothing" }, empty(`Choose a ${one} in the list.`)));
}

// The document over the dashboard: at the side, or in a window that keeps everything behind it still.
function renderPanel() {
  const panel = byId("panel");
  const shown = state.view ? null : state.document;
  const full = Boolean(shown && state.full);
  document.body.classList.toggle("with-panel", Boolean(shown));
  document.documentElement.classList.toggle("still", full);
  for (const behind of document.querySelectorAll(".top, main")) behind.inert = full;
  byId("shade").hidden = !full;
  panel.hidden = !shown;
  panel.classList.toggle("full", full);
  for (const [name, value] of [["role", "dialog"], ["aria-modal", "true"]]) {
    if (full) panel.setAttribute(name, value);
    else panel.removeAttribute(name);
  }
  if (!shown) return;
  update(panel,
    h("div", { class: "panel-top" }, documentTop(shown), h("div", { class: "panel-buttons" },
      full ? h("button", { type: "button", class: "close", "data-key": "minimize", "data-minimize": "" }, "To the side")
        : h("button", { type: "button", class: "close", "data-key": "expand", "data-expand": "" }, "Expand"),
      h("button", { type: "button", class: "close", "data-key": "close", "data-close": "",
        "aria-label": "Close the document" }, "Close"))),
    h("div", { class: "panel-body", "data-key": shown.ref }, documentText(shown)));
}

const renderDocument = () => (state.view ? render() : renderPanel());

async function read(path, signal) {
  const answer = await fetch(path, { signal });
  const text = await answer.text();
  let value = null;
  try {
    value = JSON.parse(text);
  } catch {
    throw new Error("The dashboard gave an unreadable answer.");
  }
  if (!answer.ok) throw Object.assign(new Error(value.error), { known: true });
  return { text, value };
}

const ofProject = (project, view) => `/api/project/${encodeURIComponent(project)}/${view}`;

async function refreshDocument() {
  const shown = state.document;
  const { project, abort } = state;
  if (!shown) return;
  const target = resolve(shown.ref);
  let next = { error: "This document is not in the project any more." };
  if (target) {
    try {
      const { value } = await read(`${ofProject(project, "document")}?path=${encodeURIComponent(target.path)}`,
        abort.signal);
      next = { ...target, text: value.text, truncated: value.truncated, worktree: value.worktree, error: null };
    } catch (error) {
      if (!error.known) return; // The server is gone: keep what is on screen.
      next = { ...target, error: error.message };
    }
  }
  if (state.document !== shown) return; // Another document was opened meanwhile.
  if (Object.entries(next).some(([key, value]) => shown[key] !== value)) {
    Object.assign(shown, next);
    renderDocument();
  }
}

async function followHash() {
  const { view, ref: name, full } = place();
  const moved = view !== state.view;
  if (moved) {
    if (!state.view) state.scroll = scrollY;
    if (state.document?.ref !== name) state.document = null;
    Object.assign(state, { view, full });
    renderPanel();
    render();
    scrollTo(0, view ? 0 : state.scroll);
  }
  if (!name) {
    if (!state.document) return;
    state.document = null;
    renderDocument();
    if (state.opener?.isConnected) state.opener.focus({ preventScroll: true });
    state.opener = null;
    return;
  }
  if (!state.snapshot) return;
  if (state.document?.ref === name) {
    if (state.full === full) return;
    state.full = full;
    renderPanel();
    focusDocument();
    return;
  }
  state.full = full;
  state.document = { ref: name, title: name, path: "", text: null, ...resolve(name) };
  renderDocument();
  if (state.view) document.querySelector(".list [aria-current]")?.scrollIntoView({ block: "nearest" });
  await refreshDocument();
  focusDocument();
}

const focusDocument = () => document.querySelector(state.view ? ".sheet h2" : "#panel h2")?.focus({ preventScroll: true });

const closePanel = () => {
  history.pushState(null, "", location.pathname + location.search);
  followHash();
};

async function refresh(names) {
  const target = state;
  if (!target.project) return;
  const answers = await Promise.allSettled(names.map((name) =>
    read(ofProject(target.project, name), target.abort.signal)));
  if (target !== state) return; // Another project was opened meanwhile.
  let changed = Date.now() - state.rendered > 30000; // Relative times move even when nothing else does.
  answers.forEach((answer, index) => {
    const name = names[index];
    if (answer.status === "fulfilled") {
      changed ||= state.texts[name] !== answer.value.text;
      state.texts[name] = answer.value.text;
      state[name] = answer.value.value;
    }
    if (answer.status === "rejected" && answer.reason.known && name !== "snapshot") {
      changed ||= state[name]?.error !== answer.reason.message;
      state[name] = { error: answer.reason.message };
    }
    if (name === "snapshot") {
      const reason = answer.reason;
      const error = !reason ? null : reason.known ? `The project cannot be read: ${reason.message}`
        : "The dashboard server does not answer. Start it again with: python harness serve";
      changed ||= error !== state.error;
      state.error = error;
    }
  });
  if (changed) {
    render();
    state.rendered = Date.now();
  }
}

async function refreshSnapshot() {
  await refresh(["snapshot"]);
  await (state.document ? refreshDocument() : followHash());
}

async function refreshProjects() {
  try {
    const { value } = await read("/api/projects");
    if (value.pending) return true;
    known = list(value.projects);
  } catch {
    return false; // The open project says that the server is gone.
  }
  if (!state.project && known.length) openProject(known[0].id);
  else renderTabs();
  if (!known.length) render();
  return false;
}

// Runs `work` again and again while the page is visible. The returned function runs it now.
function poll(work, pause) {
  let timer = null;
  let busy = false;
  let again = false;
  const run = async () => {
    if (busy) {
      again = true;
      return;
    }
    busy = true;
    clearTimeout(timer);
    let soon = false;
    try {
      if (!document.hidden) soon = await work();
    } finally {
      busy = false;
      timer = setTimeout(run, again ? 0 : soon ? 1000 : pause);
      again = false;
    }
  };
  document.addEventListener("visibilitychange", () => !document.hidden && run());
  run();
  return run;
}

const inUrl = (name) => new URLSearchParams(location.search).get(name);

function addressOf(project) {
  const query = new URLSearchParams({ project });
  if (chosenCategories.has(project)) query.set("category", chosenCategories.get(project));
  return `/?${query}`;
}

function openProject(project) {
  if (!inUrl("project")) history.replaceState(null, "", addressOf(project) + location.hash);
  else if (project !== inUrl("project")) history.pushState(null, "", addressOf(project));
  state.abort.abort();
  state = blank(project);
  byId("view").replaceChildren(); // Folds and scroll belong to the project that was open.
  scrollTo(0, 0);
  renderTabs();
  renderPanel();
  render();
  pollSnapshot();
  pollSlow();
}

function followUrl() {
  const project = inUrl("project");
  if (project && project !== state.project) openProject(project);
  else followHash();
}

function showTip(target) {
  const tip = byId("tip");
  const source = target instanceof Element ? target.closest("[data-tip]") : null;
  tip.hidden = !source;
  if (!source) return;
  tip.replaceChildren(h("strong", null, source.dataset.tipTitle ?? ""),
    ...source.dataset.tip.split("\n").map((text) => h("span", null, text)));
  const box = source.getBoundingClientRect();
  const left = Math.min(box.left + box.width / 2, innerWidth - tip.offsetWidth - 12);
  const above = box.top - tip.offsetHeight - 6;
  tip.style.left = `${Math.max(12, left)}px`;
  tip.style.top = `${above > 96 ? above : box.bottom + 6}px`;
}

function activateTab(tab) {
  if (tab.closest("#projects")) {
    if (tab.dataset.key !== state.project) openProject(tab.dataset.key);
  } else {
    chooseCategory(tab.dataset.key);
  }
}

function moveInTabs(event, tab) {
  const row = [...tab.closest("[role=tablist]").querySelectorAll("[role=tab]")];
  const at = row.indexOf(tab);
  const next = { ArrowRight: (at + 1) % row.length, ArrowLeft: (at + row.length - 1) % row.length, Home: 0,
    End: row.length - 1, " ": at, Enter: at }[event.key];
  if (next === undefined || event.ctrlKey || event.altKey || event.metaKey) return;
  event.preventDefault();
  row[next].focus();
  activateTab(row[next]);
}

byId("nav").append(...SECTIONS.map(([id, title]) => h("button", { type: "button", "data-nav": id }, title)));
document.addEventListener("click", (event) => {
  const tab = event.target.closest("[role=tab]");
  if (tab && !event.ctrlKey && !event.metaKey && !event.shiftKey) {
    event.preventDefault();
    activateTab(tab);
  }
  const anchor = event.target.closest('a[href^="#open="]');
  if (anchor && !anchor.closest("#panel")) state.opener = anchor;
  if (anchor && !event.ctrlKey && !event.metaKey && !event.shiftKey) {
    const ref = new URLSearchParams(anchor.hash.slice(1)).get("open");
    const again = !anchor.closest("#panel") && ref === state.document?.ref; // A second click on a card opens the window.
    event.preventDefault();
    location.hash = state.view ? inLibrary(libraryOf(ref), ref) : state.full || again ? inFull(ref) : hashOf(ref);
  }
  const section = event.target.closest("[data-section]")?.dataset.section;
  if (section) byId(section)?.scrollIntoView({ block: "start" });
  const nav = event.target.closest("[data-nav]")?.dataset.nav;
  if (nav && Object.hasOwn(LIBRARIES, nav)) {
    location.hash = inLibrary(nav);
  } else if (nav) {
    if (state.view) closePanel();
    byId(nav)?.scrollIntoView({ block: "start" });
  }
  if (event.target.closest("[data-close]")) closePanel();
  if (event.target.closest("[data-expand]")) location.hash = inFull(state.document.ref);
  if (event.target.closest("[data-minimize]")) location.hash = hashOf(state.document.ref);
});
document.addEventListener("keydown", (event) => {
  const tab = event.target.closest?.("[role=tab]");
  if (tab) moveInTabs(event, tab);
  if (event.key !== "Escape") return;
  byId("tip").hidden = true;
  if (!state.document || state.view) return;
  if (state.full) location.hash = hashOf(state.document.ref);
  else closePanel();
});
document.addEventListener("pointerover", (event) => showTip(event.target));
document.addEventListener("focusin", (event) => showTip(event.target));
document.addEventListener("scroll", () => { byId("tip").hidden = true; }, { passive: true });
addEventListener("popstate", followUrl);
addEventListener("hashchange", followUrl);
state = blank(inUrl("project"));
if (inUrl("project") && inUrl("category")) chosenCategories.set(inUrl("project"), inUrl("category"));
const pollSnapshot = poll(refreshSnapshot, SNAPSHOT_MS);
const pollSlow = poll(async () => {
  await refresh(["git", "stats"]);
  return Boolean(state.git?.pending || state.stats?.pending);
}, SLOW_MS);
poll(refreshProjects, TABS_MS);
