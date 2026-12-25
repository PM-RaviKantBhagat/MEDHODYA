// Fails if Hindi or English is missing a string, or if a string looks untranslated.
import { readFileSync } from "node:fs";

const SAME_IN_BOTH = new Set(["brand", "languages.hi", "languages.en"]);
const load = (l) => flatten(JSON.parse(readFileSync(new URL(`../apps/web/messages/${l}.json`, import.meta.url), "utf8")));
const flatten = (node, path = "") =>
  Object.entries(node).flatMap(([k, v]) => (typeof v === "object" ? flatten(v, `${path}${k}.`) : [[path + k, v]]));
const placeholders = (s) => [...new Set(s.match(/\{\s*\w+(?=\s*[,}])|<\w+>/g) ?? [])].sort().join(" ");

const hi = new Map(load("hi"));
const en = new Map(load("en"));
const problems = [];
for (const key of new Set([...hi.keys(), ...en.keys()])) {
  const [h, e] = [hi.get(key), en.get(key)];
  if (!h?.trim()) problems.push(`${key}: missing in Hindi`);
  else if (!e?.trim()) problems.push(`${key}: missing in English`);
  else if (placeholders(h) !== placeholders(e)) problems.push(`${key}: placeholders differ`);
  else if (SAME_IN_BOTH.has(key)) continue;
  else if (!/\p{Script=Devanagari}/u.test(h) && !/^\{\w+\}(, \{\w+\})+$/.test(h)) problems.push(`${key}: Hindi text is not in Hindi`);
  else if (/\p{Script=Devanagari}/u.test(e)) problems.push(`${key}: English text contains Hindi`);
}
if (problems.length) {
  console.error(problems.join("\n"));
  process.exit(1);
}
console.log(`${en.size} strings, all present in Hindi and English`);
