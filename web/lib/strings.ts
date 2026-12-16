// Every visible string in the interface. English and Hindi columns are copied verbatim from the
// product specification's fixed-string tables (App. D, then I14, then I15). Nothing here is
// produced by a model. Format rule (read by scripts/check-build.mjs): one entry per line,
// `  KEY: { en: "...", hi: "..." },`.

export const STRINGS = {
  // App. D: fixed strings
  APP_NAME: { en: "Pesha: NCO occupation finder", hi: "पेशा: एनसीओ व्यवसाय खोज" },
  APP_WORDMARK: { en: "Pesha", hi: "पेशा" },
  APP_DESCRIPTOR: { en: "NCO occupation finder", hi: "एनसीओ व्यवसाय खोज" },
  TAGLINE: { en: "Describe the work in any language. Get the official occupation code.", hi: "काम को किसी भी भाषा में लिखिए। आधिकारिक व्यवसाय कोड पाइए।" },
  PLACEHOLDER: { en: "e.g. press wala, खेत में मजदूरी, tailor", hi: "जैसे: press wala, खेत में मजदूरी, tailor" },
  BTN_SEARCH: { en: "Search", hi: "खोजें" },
  PRIVACY: { en: "Do not enter names, phone numbers or ID numbers.", hi: "नाम, फ़ोन नंबर या पहचान संख्या न लिखें।" },
  MSG_BUSY: { en: "Too many searches from this connection. Wait a minute and try again.", hi: "इस कनेक्शन से बहुत अधिक खोजें हुईं। एक मिनट रुककर फिर कोशिश करें।" },
  MSG_EMPTY: { en: "Type what the worker does, in a few words.", hi: "कुछ शब्दों में लिखिए कि कामगार क्या काम करता है।" },
  MSG_LOW: { en: "These may not fit. Read the description before choosing.", hi: "हो सकता है ये ठीक न बैठें। चुनने से पहले विवरण पढ़ें।" },
  MSG_DEGRADED: { en: "Meaning search is unavailable right now. Showing keyword matches only.", hi: "अर्थ से खोज अभी उपलब्ध नहीं है। केवल शब्दों के मिलान से नतीजे दिखाए जा रहे हैं।" },
  MSG_LOADING: { en: "The model is still loading. Showing keyword matches for now; try again in a minute.", hi: "मॉडल अभी लोड हो रहा है। फ़िलहाल शब्दों के मिलान से नतीजे; एक मिनट बाद फिर कोशिश करें।" },
  MSG_UNMEASURED: { en: "We have not yet measured accuracy for this script.", hi: "इस लिपि के लिए सटीकता अभी मापी नहीं गई है।" },
  MSG_UNOFFICIAL: { en: "Unofficial tool. Not a government document. Data: NCO-2015, Directorate General of Employment.", hi: "यह अनौपचारिक टूल है। यह सरकारी दस्तावेज़ नहीं है। डेटा: एनसीओ-2015, रोज़गार महानिदेशालय।" },
  BTN_COPY: { en: "Copy code", hi: "कोड कॉपी करें" },
  COPIED: { en: "Code copied.", hi: "कोड कॉपी हो गया।" },
  LNK_COMPARE: { en: "Compare with keyword search", hi: "शब्द-खोज से तुलना करें" },
  COL_KEYWORD: { en: "Keyword search (BM25)", hi: "शब्द-खोज (BM25)" },
  COL_MEANING: { en: "Meaning search (Param 2 + keyword)", hi: "अर्थ-खोज (Param 2 + शब्द)" },
  SRC_LINE: { en: "Source: NCO-2015 Volume II. Shown as published.", hi: "स्रोत: एनसीओ-2015 खंड II। जैसा प्रकाशित है वैसा दिखाया गया।" },
  SRC_API: { en: "Answered with Param 2 Embedding, through BharatGen's API.", hi: "Param 2 Embedding से उत्तर, BharatGen के API के ज़रिए।" },
  SRC_CACHE: { en: "Answered with a Param 2 vector computed earlier for this exact text.", hi: "इसी पाठ के लिए पहले से निकाले गए Param 2 वेक्टर से उत्तर।" },
  SRC_KEYWORD: { en: "Answered by keyword search only. No model was used.", hi: "केवल शब्द-खोज से उत्तर। कोई मॉडल इस्तेमाल नहीं हुआ।" },
  TAG_CATCHALL: { en: "Catch-all category. Prefer a specific one if it fits.", hi: "सामान्य श्रेणी। कोई खास श्रेणी ठीक बैठे तो वही चुनें।" },
  BTN_SLIP: { en: "Print slip", hi: "पर्ची छापें" },
  BTN_BROWSE: { en: "Browse the list", hi: "सूची देखें" },

  // I14: strings for later additions
  SLIP_TITLE: { en: "Occupation record", hi: "व्यवसाय का विवरण" },
  SLIP_WORDS: { en: "In the worker's words", hi: "कामगार के शब्दों में" },
  BROWSE_ROOT: { en: "All divisions", hi: "सभी प्रभाग" },
  EV_TITLE: { en: "Matched the title", hi: "शीर्षक से मिला" },
  EV_DESC: { en: "Matched the description", hi: "विवरण से मिला" },
  EV_FAMILY: { en: "Matched the family description", hi: "परिवार के विवरण से मिला" },
  EV_HI: { en: "Matched the Hindi name", hi: "हिंदी नाम से मिला" },
  EV_KEYWORD: { en: "Matched words in the title or description", hi: "शीर्षक या विवरण के शब्दों से मिला" },
  QP_HEAD: { en: "Qualification packs (NSQF)", hi: "योग्यता पैक (NSQF)" },
  BTN_CONFIRM: { en: "Confirm this occupation", hi: "यह व्यवसाय चुनें" },
  CONFIRMED: { en: "Saved.", hi: "सहेज लिया गया।" },

  // I15: landing page
  LP_EYEBROW: { en: "Built on Param 2 Embedding · BharatGen Embeddathon 2026", hi: "Param 2 Embedding पर बना · BharatGen Embeddathon 2026" },
  LP_TITLE: { en: "Find the official occupation for any job, in the worker's own words.", hi: "कामगार के अपने शब्दों में, किसी भी काम का आधिकारिक व्यवसाय खोजिए।" },
  LP_SUB: { en: "Type how a worker describes their work, in Hindi, Hinglish or English. You get the closest occupations from India's National Classification of Occupations (NCO-2015), with their codes and the government's own descriptions.", hi: "कामगार अपने काम के बारे में जैसे बताता है, वैसे ही हिंदी, हिंग्लिश या अंग्रेज़ी में लिखिए। आपको भारत के राष्ट्रीय व्यवसाय वर्गीकरण (एनसीओ-2015) से सबसे नज़दीकी व्यवसाय, उनके कोड और सरकार के अपने विवरण के साथ मिलेंगे।" },
  LP_CTA: { en: "Try it", hi: "आज़माएँ" },
  LP_COMPARE_TITLE: { en: "Meaning, not just matching words", hi: "केवल शब्द नहीं, अर्थ" },
  LP_COMPARE_SUB: { en: "The same words through plain keyword search and through this tool. This is live output, not a mock-up.", hi: "एक ही शब्द, साधारण शब्द-खोज में और इस टूल में। यह असली नतीजा है, नमूना नहीं।" },
  LP_HOW_TITLE: { en: "How it works", hi: "यह कैसे काम करता है" },
  LP_HOW_1: { en: "You type the work the way the worker said it.", hi: "आप काम को वैसे ही लिखते हैं जैसे कामगार ने बताया।" },
  LP_HOW_2: { en: "Param 2 Embedding compares its meaning with every official occupation, and keyword search checks the words.", hi: "Param 2 Embedding उसके अर्थ की तुलना हर आधिकारिक व्यवसाय से करता है, और शब्द-खोज शब्दों को मिलाती है।" },
  LP_HOW_3: { en: "You see the five closest official occupations, with codes and descriptions exactly as published.", hi: "आपको पाँच सबसे नज़दीकी आधिकारिक व्यवसाय दिखते हैं, कोड और विवरण ठीक वैसे जैसे प्रकाशित हैं।" },
  LP_RESULTS_TITLE: { en: "Measured, not claimed", hi: "दावा नहीं, माप" },
  LP_RESULTS_SUB: { en: "Accuracy on job descriptions written by real people and labelled before the tool saw them. The numbers come from the evaluation report in the repository.", hi: "असली लोगों के लिखे काम के विवरणों पर सटीकता, जिन्हें टूल के देखने से पहले लेबल किया गया। आँकड़े रिपॉज़िटरी की मूल्यांकन रिपोर्ट से आते हैं।" },
  LP_ONEMODEL_TITLE: { en: "One model. Nothing generated.", hi: "एक मॉडल। कुछ भी गढ़ा नहीं गया।" },
  LP_ONEMODEL_BODY: { en: "The only AI model is Param 2 Embedding. It turns text into numbers that capture meaning; it does not write. Every title and description on screen is shown as published by the Directorate General of Employment.", hi: "एकमात्र एआई मॉडल Param 2 Embedding है। यह पाठ को अर्थ पकड़ने वाली संख्याओं में बदलता है; यह लिखता नहीं। स्क्रीन पर हर शीर्षक और विवरण वैसा ही है जैसा रोज़गार महानिदेशालय ने प्रकाशित किया।" },
  LP_SOURCES: { en: "Data: National Classification of Occupations 2015, Directorate General of Employment, Ministry of Labour and Employment.", hi: "डेटा: राष्ट्रीय व्यवसाय वर्गीकरण 2015, रोज़गार महानिदेशालय, श्रम एवं रोज़गार मंत्रालय।" },
  LP_NOT_MEASURED: { en: "not measured", hi: "मापा नहीं गया" },
  LNK_README: { en: "How it was built", hi: "यह कैसे बना" },
  LNK_SOURCE: { en: "Source code", hi: "सोर्स कोड" },

  // Labels the landing page's results table needs, which the tables above do not
  // list. Metric and system names are the evaluation report's own (reports/eval.md) and stay untranslated.
  EV_SYS_BM25: { en: "BM25", hi: "BM25" },
  EV_SYS_DENSE: { en: "Dense", hi: "Dense" },
  EV_SYS_FULL: { en: "Full", hi: "Full" },
  EV_HIT1: { en: "Hit@1", hi: "Hit@1" },
  EV_HIT5: { en: "Hit@5", hi: "Hit@5" },
  EV_CI: { en: "95% CI", hi: "95% CI" },
} as const;

export type StringKey = keyof typeof STRINGS;
export type Lang = "en" | "hi";

export function isStringKey(value: unknown): value is StringKey {
  return typeof value === "string" && Object.prototype.hasOwnProperty.call(STRINGS, value);
}

/** The string in a given language. */
export function str(key: StringKey, lang: Lang): string {
  return STRINGS[key][lang];
}

/** The English string for a key. Used where no React context exists (page metadata); components use useI18n().t. */
export function t(key: StringKey): string {
  return str(key, "en");
}
