// A small Markdown renderer. It creates DOM nodes and text nodes only, so nothing in a document can become markup.

const MAX_DEPTH = 12;
const LIST_ITEM = /^( *)([-*+]|\d{1,9}[.)])( +|$)(.*)$/;
const FENCE = /^ {0,3}(`{3,}|~{3,})\s*([\w+-]*)/;
const HEADING = /^ {0,3}(#{1,6})\s+(.*?)\s*#*$/;
const RULE = /^ {0,3}([-*_])( *\1){2,} *$/;
const QUOTE = /^ {0,3}> ?/;
const TABLE_LINE = /^ *\|?( *:?-+:? *\|)+( *:?-+:? *)?$/;

const INLINE = new RegExp([
  /(?<ticks>`+)(?<code>[^`]|[^`].*?[^`])\k<ticks>(?!`)/,
  /!\[(?<alt>[^\]]*)\]\((?<image>[^()\s]*)[^()]*\)/,
  /\[\[(?<page>[^[\]|]+)(?:\|(?<label>[^[\]]+))?\]\]/,
  /\[(?<text>(?:[^[\]]|\[[^[\]]*\])+)\]\((?<href>[^()\s]+)(?:\s+"[^"]*")?\)/,
  /(?<url>https?:\/\/[^\s<>()[\]"'`]*[^\s<>()[\]"'`.,;:!?])/,
  /\*\*(?<bold>\S|\S.*?\S)\*\*/,
  /~~(?<strike>\S|\S.*?\S)~~/,
  /\*(?<star>[^\s*]|[^\s*][^*]*[^\s*])\*/,
  /(?<![\w_])_(?<under>[^\s_]|[^\s_][^_]*[^\s_])_(?![\w_])/,
  /(?<![\w-])(?<id>[TI]-\d{4,})(?![\w-])/,
].map((part) => part.source).join("|"), "s");

// `link(kind, target)` returns {href, title} for a known target, or null. Kinds: "id", "page", "path".
export function renderMarkdown(source, link) {
  const { header, body } = splitHeader(source.replace(/\r\n?/g, "\n").replace(/\t/g, "    "));
  const root = element("div", "markdown");
  if (header.length) root.append(renderHeader(header, link));
  root.append(...blocks(body, link, 0));
  return root;
}

// Text with task, issue and page references as links, for one-line values.
export function renderInline(text, link) {
  return inline(String(text), link, true);
}

function element(name, className) {
  const node = document.createElement(name);
  if (className) node.className = className;
  return node;
}

function splitHeader(text) {
  const lines = text.split("\n");
  const end = lines[0].trim() === "---" ? lines.findIndex((line, i) => i > 0 && line.trim() === "---") : -1;
  return end < 0 ? { header: [], body: lines } : { header: lines.slice(1, end), body: lines.slice(end + 1) };
}

function renderHeader(lines, link) {
  const list = element("dl", "fields");
  let value = null;
  for (const line of lines) {
    const field = /^([\w-]+):\s*(.*)$/.exec(line);
    if (field && (field[1] === "id" || field[1] === "title")) {
      value = null; // The panel shows both above the document.
    } else if (field) {
      const name = element("dt");
      name.textContent = field[1].replaceAll("_", " ");
      value = element("dd");
      value.append(...inline(field[2].replace(/^\[(?!\[)(.*)\]$/, "$1"), link));
      list.append(name, value);
    } else if (value && line.trim()) {
      value.append(value.hasChildNodes() ? ", " : "", ...inline(line.trim().replace(/^- /, ""), link));
    }
  }
  for (const empty of [...list.querySelectorAll("dd")].filter((node) => !node.textContent.trim())) {
    empty.previousSibling.remove();
    empty.remove();
  }
  return list;
}

function startsBlock(line) {
  return HEADING.test(line) || FENCE.test(line) || QUOTE.test(line) || RULE.test(line) || LIST_ITEM.test(line);
}

function blocks(lines, link, depth) {
  if (depth > MAX_DEPTH) return [lines.join("\n")];
  const nodes = [];
  let at = 0;
  while (at < lines.length) {
    const line = lines[at];
    if (!line.trim()) {
      at += 1;
    } else if (FENCE.test(line)) {
      const mark = FENCE.exec(line)[1];
      const start = ++at;
      while (at < lines.length && !lines[at].trim().startsWith(mark)) at += 1;
      const code = element("code");
      code.textContent = lines.slice(start, at).join("\n");
      const box = element("pre");
      box.tabIndex = 0;
      box.append(code);
      nodes.push(box);
      at += 1;
    } else if (HEADING.test(line)) {
      const [, marks, text] = HEADING.exec(line);
      const heading = element(`h${Math.min(6, marks.length + 2)}`, `level-${marks.length}`);
      heading.append(...inline(text, link));
      nodes.push(heading);
      at += 1;
    } else if (RULE.test(line)) {
      nodes.push(element("hr"));
      at += 1;
    } else if (QUOTE.test(line)) {
      const start = at;
      while (at < lines.length && QUOTE.test(lines[at])) at += 1;
      const quote = element("blockquote");
      quote.append(...blocks(lines.slice(start, at).map((text) => text.replace(QUOTE, "")), link, depth + 1));
      nodes.push(quote);
    } else if (LIST_ITEM.test(line)) {
      const [list, next] = readList(lines, at, link, depth);
      nodes.push(list);
      at = next;
    } else if (line.includes("|") && TABLE_LINE.test(lines[at + 1] ?? "")) {
      const start = at;
      while (at < lines.length && lines[at].includes("|")) at += 1;
      nodes.push(renderTable(lines.slice(start, at), link));
    } else {
      const start = at++;
      while (at < lines.length && lines[at].trim() && !startsBlock(lines[at])) at += 1;
      const paragraph = element("p");
      paragraph.append(...inline(lines.slice(start, at).map((text) => text.trim()).join("\n"), link));
      nodes.push(paragraph);
    }
  }
  return nodes;
}

function readList(lines, start, link, depth) {
  const [, margin, marker] = LIST_ITEM.exec(lines[start]);
  const ordered = /\d/.test(marker);
  const list = element(ordered ? "ol" : "ul");
  if (ordered && parseInt(marker, 10) !== 1) list.start = parseInt(marker, 10);
  let at = start;
  while (at < lines.length) {
    const item = LIST_ITEM.exec(lines[at]);
    if (!item || RULE.test(lines[at]) || item[1].length !== margin.length || /\d/.test(item[2]) !== ordered) break;
    const indent = item[1].length + item[2].length + 1;
    const own = [item[4]];
    at += 1;
    while (at < lines.length) {
      const line = lines[at];
      const deeper = line.search(/\S/) > margin.length;
      const blankInside = !line.trim() && (lines[at + 1] ?? "").search(/\S/) > margin.length;
      const continues = line.trim() && !startsBlock(line) && lines[at - 1].trim();
      if (!deeper && !blankInside && !continues) break;
      own.push(line.slice(Math.min(indent, Math.max(0, line.search(/\S/)))));
      at += 1;
    }
    while (at < lines.length && !lines[at].trim() && LIST_ITEM.test(lines[at + 1] ?? "")) at += 1;
    list.append(renderItem(own, link, depth));
  }
  return [list, at];
}

function renderItem(lines, link, depth) {
  const item = element("li");
  const task = /^\[([ xX])\]\s+(.*)$/.exec(lines[0]);
  if (task) {
    const done = task[1] !== " ";
    const box = element("span", done ? "check done" : "check");
    box.setAttribute("role", "img");
    box.setAttribute("aria-label", done ? "Done" : "Not done");
    item.className = "task-item";
    item.append(box);
    lines = [task[2], ...lines.slice(1)];
  }
  const content = element("div");
  for (const node of blocks(lines, link, depth + 1)) {
    if (node.nodeName === "P" && !content.hasChildNodes()) content.append(...node.childNodes);
    else content.append(node);
  }
  item.append(content);
  return item;
}

function renderTable(lines, link) {
  const cells = (line) => line.trim().replace(/^\||(?<!\\)\|$/g, "").split(/(?<!\\)\|/)
    .map((cell) => cell.trim().replaceAll("\\|", "|"));
  const table = element("table");
  lines.forEach((line, index) => {
    if (index === 1) return;
    const row = element("tr");
    for (const text of cells(line)) {
      const cell = element(index ? "td" : "th");
      cell.append(...inline(text, link));
      row.append(cell);
    }
    table.append(row);
  });
  const box = element("div", "scroll");
  box.append(table);
  return box;
}

function inline(text, link, plain = false, inLink = false) {
  const nodes = [];
  while (text) {
    const match = INLINE.exec(text);
    if (!match) break;
    if (match.index) nodes.push(text.slice(0, match.index));
    text = text.slice(match.index + match[0].length);
    nodes.push(inlineNode(match[0], match.groups, link, plain, inLink));
  }
  if (text) nodes.push(text);
  return nodes;
}

function inlineNode(raw, found, link, plain, inLink) {
  if (found.id) return inLink ? raw : reference(raw, link("id", raw));
  if (found.page) return inLink ? raw : reference(found.label ?? found.page, link("page", found.page.trim()));
  if (plain) return raw;
  if (found.code !== undefined) {
    const code = element("code");
    code.textContent = found.code;
    const target = !inLink && /^[TI]-\d{4,}$/.test(found.code) ? link("id", found.code) : null;
    if (!target) return code;
    const anchor = reference("", target);
    anchor.append(code);
    return anchor;
  }
  if (found.image !== undefined) {
    // Pictures are named, not loaded: a remote one would tell its server that the page was read.
    const note = element("span", "picture");
    note.textContent = `Picture: ${found.alt || found.image}`;
    return note;
  }
  if (found.url) return inLink ? raw : outside(found.url, [found.url]);
  if (found.href) {
    const label = inline(found.text, link, false, true);
    if (/^(https?:\/\/|mailto:)/i.test(found.href)) return inLink ? raw : outside(found.href, label);
    const target = inLink ? null : link("path", found.href);
    const node = target ? reference("", target) : element("span");
    if (!target) node.title = found.href;
    node.append(...label);
    return node;
  }
  const [name, content] = found.bold ? ["strong", found.bold] : found.strike ? ["s", found.strike]
    : ["em", found.star ?? found.under];
  const node = element(name);
  node.append(...inline(content, link, false, inLink));
  return node;
}

function reference(text, target) {
  const node = element(target ? "a" : "span", target ? "reference" : "reference missing");
  if (target) node.href = target.href;
  node.title = target ? target.title : "Not found in this project";
  node.textContent = text;
  return node;
}

function outside(href, label) {
  const anchor = element("a");
  anchor.href = href;
  anchor.target = "_blank";
  anchor.rel = "noopener noreferrer";
  anchor.append(...label);
  return anchor;
}
