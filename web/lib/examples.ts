// Example chips: gate queries from the specification's App. E, quoted exactly (they are user input, not interface text).
export const GATE_QUERIES: Record<number, string> = {
  7: "truck chalata hoon",
  8: "chowkidar",
  11: "welding ka kaam",
  17: "गाय भैंस पालते हैं, दूध बेचते हैं",
  18: "कचरा उठाने का काम",
  29: "beauty parlour",
};

// More example chips: S2 queries in other Indian languages, quoted exactly from eval/s2.jsonl (AI-written sentences;
// user input, not interface text; they are prepared examples, never evidence). Tamil fisher, Bengali tailor, Telugu
// electrician, Urdu truck driver, Marathi cook, Gujarati guard, Kannada mason, Odia mason, Malayalam electrician,
// Punjabi cook. Every chip here ranks its labelled family first from the stored vectors (checked 17 Dec).
export const S2_QUERIES: Record<string, string> = {
  "s2-ta-4": "நான் ஆற்றில் மீன் பிடிக்கிறேன்",
  "s2-bn-1": "আমি দর্জি, জামাকাপড় সেলাই করি",
  "s2-te-3": "నేను ఇళ్లలో కరెంటు వైరింగ్ పని చేస్తాను",
  "s2-ur-2": "میں لمبے روٹ پر ٹرک چلاتا ہوں",
  "s2-mr-7": "मी ढाब्यावर स्वयंपाक करतो",
  "s2-gu-8": "હું એક બિલ્ડિંગમાં ચોકીદાર છું",
  "s2-kn-5": "ನಾನು ಮೇಸ್ತ್ರಿ, ಇಟ್ಟಿಗೆ ಕಟ್ಟುತ್ತೇನೆ",
  "s2-or-5": "ମୁଁ ରାଜମିସ୍ତ୍ରୀ, ଇଟା ଗାନ୍ଥେ",
  "s2-ml-3": "ഞാൻ വീടുകളിൽ ഇലക്ട്രിക്കൽ വയറിംഗ് ചെയ്യുന്നു",
  "s2-pa-7": "ਮੈਂ ਢਾਬੇ 'ਤੇ ਖਾਣਾ ਬਣਾਉਂਦਾ ਹਾਂ",
};

/** Landing hero: gate queries 7 and 18, then Tamil, Bengali and Urdu examples. */
export const LANDING_CHIPS = [GATE_QUERIES[7], GATE_QUERIES[18], S2_QUERIES["s2-ta-4"], S2_QUERIES["s2-bn-1"],
  S2_QUERIES["s2-ur-2"]];

/** Search app: six gate queries, then the ten examples in other Indian languages. */
export const APP_CHIPS = [...[7, 8, 11, 17, 18, 29].map((n) => GATE_QUERIES[n]), ...Object.values(S2_QUERIES)];

/** Landing language section: one prepared example per language (no numbers; per-language accuracy is not measured).
 *  `native` is the language's own name for itself (an endonym), shown beside the interface name from strings.ts. */
export const LANGUAGE_EXAMPLES: { key: string; lang: string; native: string | null; query: string }[] = [
  { key: "LANG_HI_LATN", lang: "hi-Latn", native: null, query: GATE_QUERIES[7] },
  { key: "LANG_HI", lang: "hi", native: "हिन्दी", query: GATE_QUERIES[17] },
  { key: "LANG_EN", lang: "en", native: null, query: GATE_QUERIES[29] },
  { key: "LANG_TA", lang: "ta", native: "தமிழ்", query: S2_QUERIES["s2-ta-4"] },
  { key: "LANG_BN", lang: "bn", native: "বাংলা", query: S2_QUERIES["s2-bn-1"] },
  { key: "LANG_TE", lang: "te", native: "తెలుగు", query: S2_QUERIES["s2-te-3"] },
  { key: "LANG_UR", lang: "ur", native: "اردو", query: S2_QUERIES["s2-ur-2"] },
  { key: "LANG_MR", lang: "mr", native: "मराठी", query: S2_QUERIES["s2-mr-7"] },
  { key: "LANG_GU", lang: "gu", native: "ગુજરાતી", query: S2_QUERIES["s2-gu-8"] },
  { key: "LANG_KN", lang: "kn", native: "ಕನ್ನಡ", query: S2_QUERIES["s2-kn-5"] },
  { key: "LANG_OR", lang: "or", native: "ଓଡ଼ିଆ", query: S2_QUERIES["s2-or-5"] },
  { key: "LANG_ML", lang: "ml", native: "മലയാളം", query: S2_QUERIES["s2-ml-3"] },
  { key: "LANG_PA", lang: "pa", native: "ਪੰਜਾਬੀ", query: S2_QUERIES["s2-pa-7"] },
];

/** Batch page "Try with example lines": seven prepared examples in five scripts, with one empty line in the middle so
 *  the "skipped (empty)" status shows. Built only from the constants above, so every line is in the query cache. */
export const BATCH_EXAMPLE_LINES: readonly string[] = [
  GATE_QUERIES[7],
  GATE_QUERIES[17],
  S2_QUERIES["s2-ta-4"],
  S2_QUERIES["s2-bn-1"],
  "",
  S2_QUERIES["s2-ur-2"],
  GATE_QUERIES[29],
  GATE_QUERIES[8],
];
