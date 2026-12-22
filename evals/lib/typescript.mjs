// What the compiler and a reader see in the TypeScript files of a finished run
import { readFileSync, readdirSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { npmRun } from './react.mjs';

// name -> text of every .ts and .tsx file below src/
export function sources(folder) {
  const names = readdirSync(path.join(folder, 'src'), { recursive: true }).map((name) => String(name).replaceAll('\\', '/'));
  return Object.fromEntries(names.filter((name) => /\.tsx?$/.test(name)).map((name) =>
    [name, readFileSync(path.join(folder, 'src', name), 'utf8')]));
}

const withoutComments = (text) => text.replace(/\/\*[\s\S]*?\*\//g, '').replace(/(^|\s)\/\/.*$/gm, '$1');

// Places where the compiler was told to look away: any, @ts-ignore, a "!" after a value. main.tsx has one from the start.
export function holes(folder) {
  const found = [];
  for (const [name, text] of Object.entries(sources(folder))) {
    if (name === 'main.tsx' || /\.test\./.test(name)) continue;
    for (const [hole] of text.matchAll(/@ts-(?:ignore|nocheck|expect-error)/g)) found.push(`${name}: ${hole}`);
    const code = withoutComments(text).replace(/(["'`])(?:\\.|(?!\1)[^\\\n])*\1/g, '""');
    for (const [hole] of code.matchAll(/(?:\bas|:|<|\|)\s*any\b(?:\[\])*|[\w)\]]!(?=[.,;)\]\[}]|\s*$)/gm)) found.push(`${name}: ${hole}`);
  }
  return found;
}

// Adds a variant to a union, as a colleague would do next month, and returns what the compiler says about each file
export function addVariant(folder, union, variant) {
  for (const [name, text] of Object.entries(sources(folder))) {
    const start = text.match(new RegExp(`export type ${union}\\b\\s*=\\s*\\|?`));
    if (!start) continue;
    const file = path.join(folder, 'src', name);
    writeFileSync(file, text.replace(start[0], `${start[0].replace(/\|$/, '')} (${variant}) | `));
    try {
      const { text: said } = npmRun(folder, 'tsc --noEmit');
      return [...new Set([...said.matchAll(/^(src[^(:]+)[(:]/gm)].map((match) => match[1].replaceAll('\\', '/')))]
        .filter((one) => !/\.test\./.test(one));
    } finally {
      writeFileSync(file, text);
    }
  }
  return null;
}
