// Unicode-range checks (a formula, not a model): the first Indian script found in a text sets its `lang`
// attribute, so screen readers and the browser's own fonts treat it as that language. Devanagari is "hi";
// Marathi and Nepali share the script, and the attribute cannot tell them apart.
const SCRIPT_LANGS: [RegExp, string][] = [
  [/[\u0900-\u097F]/, "hi"],
  [/[\u0980-\u09FF]/, "bn"],
  [/[\u0A00-\u0A7F]/, "pa"],
  [/[\u0A80-\u0AFF]/, "gu"],
  [/[\u0B00-\u0B7F]/, "or"],
  [/[\u0B80-\u0BFF]/, "ta"],
  [/[\u0C00-\u0C7F]/, "te"],
  [/[\u0C80-\u0CFF]/, "kn"],
  [/[\u0D00-\u0D7F]/, "ml"],
  [/[\u0600-\u06FF]/, "ur"],
];

export function langOf(text: string): string | undefined {
  for (const [range, lang] of SCRIPT_LANGS) if (range.test(text)) return lang;
  return undefined;
}

/** Splits an 8-digit occupation code "7531.0100" into family part and suffix for styling. */
export function splitCode(code: string): [string, string] {
  const dot = code.indexOf(".");
  return dot < 0 ? [code, ""] : [code.slice(0, dot), code.slice(dot)];
}
