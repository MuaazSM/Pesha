// Example chips: gate queries from the specification's App. E, quoted exactly (they are user input, not interface text).
export const GATE_QUERIES: Record<number, string> = {
  1: "raj mistri ka kaam",
  13: "बढ़ई का काम",
  17: "गाय भैंस पालते हैं, दूध बेचते हैं",
  22: "press wala",
  24: "maid",
  25: "delivery boy",
};

// More example chips: S2 queries in other Indian languages, quoted exactly from eval/s2.jsonl (AI-written test
// set; user input, not interface text). Tamil fisher, Bengali tailor, Telugu electrician, Urdu truck driver,
// Marathi cook, Gujarati guard.
export const S2_QUERIES: Record<string, string> = {
  "s2-ta-4": "நான் ஆற்றில் மீன் பிடிக்கிறேன்",
  "s2-bn-1": "আমি দর্জি, জামাকাপড় সেলাই করি",
  "s2-te-3": "నేను ఇళ్లలో కరెంటు వైరింగ్ పని చేస్తాను",
  "s2-ur-2": "میں لمبے روٹ پر ٹرک چلاتا ہوں",
  "s2-mr-7": "मी ढाब्यावर स्वयंपाक करतो",
  "s2-gu-8": "હું એક બિલ્ડિંગમાં ચોકીદાર છું",
};

/** Landing hero: gate queries 1 and 13, then Tamil, Bengali and Urdu examples. */
export const LANDING_CHIPS = [GATE_QUERIES[1], GATE_QUERIES[13], S2_QUERIES["s2-ta-4"], S2_QUERIES["s2-bn-1"],
  S2_QUERIES["s2-ur-2"]];

/** Search app: gate queries 1, 13, 17, 22, 24 and 25, then the six S2 examples. */
export const APP_CHIPS = [...[1, 13, 17, 22, 24, 25].map((n) => GATE_QUERIES[n]), ...Object.values(S2_QUERIES)];
