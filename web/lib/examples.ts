// Example chips: gate queries from the specification's App. E, quoted exactly (they are user input, not interface text).
export const GATE_QUERIES: Record<number, string> = {
  1: "raj mistri ka kaam",
  13: "बढ़ई का काम",
  17: "गाय भैंस पालते हैं, दूध बेचते हैं",
  22: "press wala",
  24: "maid",
  25: "delivery boy",
};

/** Landing hero: gate queries 1, 13 and 22. */
export const LANDING_CHIPS = [1, 13, 22].map((n) => GATE_QUERIES[n]);

/** Search app: gate queries 1, 13, 17, 22, 24 and 25. */
export const APP_CHIPS = [1, 13, 17, 22, 24, 25].map((n) => GATE_QUERIES[n]);
