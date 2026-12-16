// Unicode-range check (a formula, not a model): text containing Devanagari is marked lang="hi".
const DEVANAGARI = /[ऀ-ॿ]/;

export function langOf(text: string): "hi" | undefined {
  return DEVANAGARI.test(text) ? "hi" : undefined;
}

/** Splits an 8-digit occupation code "7531.0100" into family part and suffix for styling. */
export function splitCode(code: string): [string, string] {
  const dot = code.indexOf(".");
  return dot < 0 ? [code, ""] : [code.slice(0, dot), code.slice(dot)];
}
