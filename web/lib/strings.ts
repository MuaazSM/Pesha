// Every visible string in the interface. English and Hindi columns are copied verbatim from the
// product specification's fixed-string tables (App. D, then I14, then I15), then the strings the team
// added for batch coding and related occupations. Nothing here is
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
  LP_SUB: { en: "Type how a worker describes their work, in any Indian language or English. You get the closest occupations from India's National Classification of Occupations (NCO-2015), with their codes and the government's own descriptions.", hi: "कामगार अपने काम के बारे में जैसे बताता है, वैसे ही किसी भी भारतीय भाषा या अंग्रेज़ी में लिखिए। आपको भारत के राष्ट्रीय व्यवसाय वर्गीकरण (एनसीओ-2015) से सबसे नज़दीकी व्यवसाय मिलेंगे, उनके कोड और सरकार के अपने विवरण के साथ।" },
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
  // Added by the team: batch coding and related occupations
  NAV_SEARCH: { en: "Search", hi: "खोज" },
  NAV_BATCH: { en: "Many at once", hi: "एक साथ कई" },
  NAV_BROWSE: { en: "Browse the list", hi: "सूची देखें" },
  BATCH_TITLE: { en: "Code many workers at once", hi: "एक साथ कई कामगारों का कोड" },
  BATCH_SUB: { en: "Paste one description per line, in any language, or open a CSV file. You get the closest official occupation family for each line, with its occupations and e-Shram codes to choose from, and every line the tool is unsure about is marked for a person to check.", hi: "हर लाइन में एक विवरण चिपकाइए, किसी भी भाषा में, या CSV फ़ाइल खोलिए। हर लाइन के लिए सबसे नज़दीकी आधिकारिक व्यवसाय परिवार मिलेगा, चुनने के लिए उसके व्यवसायों और ई-श्रम कोड के साथ, और जिस लाइन पर टूल को भरोसा नहीं है उसे किसी व्यक्ति के जाँचने के लिए चिह्नित किया जाएगा।" },
  BATCH_INPUT_LABEL: { en: "Descriptions, one per line", hi: "विवरण, हर लाइन में एक" },
  BATCH_OPEN_CSV: { en: "Open a CSV file", hi: "CSV फ़ाइल खोलें" },
  BATCH_CSV_HINT: { en: "The first column of each row is used. A first row named text or description is skipped.", hi: "हर पंक्ति का पहला कॉलम लिया जाता है। text या description नाम की पहली पंक्ति छोड़ दी जाती है।" },
  BATCH_LIMIT: { en: "Up to 200 lines at a time.", hi: "एक बार में अधिकतम 200 लाइनें।" },
  BATCH_TOO_MANY: { en: "Only the first 200 lines will be coded.", hi: "केवल पहली 200 लाइनों का कोड निकाला जाएगा।" },
  BTN_BATCH_RUN: { en: "Find codes", hi: "कोड खोजें" },
  BATCH_RUNNING: { en: "Finding codes…", hi: "कोड खोजे जा रहे हैं…" },
  BTN_BATCH_DOWNLOAD: { en: "Download CSV", hi: "CSV डाउनलोड करें" },
  BATCH_SUMMARY_OK: { en: "Confident", hi: "भरोसेमंद" },
  BATCH_SUMMARY_CHECK: { en: "Check by hand", hi: "हाथ से जाँचें" },
  BATCH_COL_LINE: { en: "Line", hi: "लाइन" },
  BATCH_COL_TEXT: { en: "Description", hi: "विवरण" },
  BATCH_COL_FAMILY: { en: "Closest family", hi: "सबसे नज़दीकी परिवार" },
  BATCH_COL_OCCUPATION: { en: "Occupations to check, most similar first", hi: "जाँचने के लिए व्यवसाय, सबसे मिलते-जुलते पहले" },
  BATCH_COL_STATUS: { en: "Status", hi: "स्थिति" },
  BATCH_STATUS_OK: { en: "ok", hi: "ठीक" },
  BATCH_STATUS_CHECK: { en: "check", hi: "जाँचें" },
  BATCH_STATUS_SKIPPED: { en: "skipped (empty)", hi: "छोड़ा गया (ख़ाली)" },
  BATCH_OPEN_ROW: { en: "Open in search", hi: "खोज में खोलें" },
  RELATED_HEAD: { en: "Related occupation families", hi: "मिलते-जुलते व्यवसाय परिवार" },
  RELATED_NOTE: { en: "Families whose official descriptions are closest in meaning to this one. Useful when the first answer is near but not right, or to see neighbouring work and training.", hi: "वे परिवार जिनके आधिकारिक विवरण अर्थ में इसके सबसे क़रीब हैं। तब काम आते हैं जब पहला उत्तर क़रीब हो पर सही न हो, या आसपास के काम और प्रशिक्षण देखने के लिए।" },
  QP_NOTE: { en: "National Skills Qualification Framework packs for this occupation, as published.", hi: "इस व्यवसाय के लिए राष्ट्रीय कौशल योग्यता ढांचा (NSQF) पैक, जैसे प्रकाशित हैं।" },
  LP_LANG_TITLE: { en: "Any Indian language in, the official code out", hi: "कोई भी भारतीय भाषा लिखिए, आधिकारिक कोड पाइए" },
  LP_LANG_SUB: { en: "The official descriptions are in English. Param 2 matches meaning across languages, so a description in Tamil or Urdu can still find them, where keyword search cannot. Try a prepared example below. Accuracy for each language is not measured yet.", hi: "आधिकारिक विवरण अंग्रेज़ी में हैं। Param 2 भाषाओं के पार अर्थ मिलाता है, इसलिए तमिल या उर्दू में लिखा विवरण भी उन्हें ढूँढ सकता है, जहाँ कीवर्ड खोज नहीं ढूँढ पाती। नीचे दिया तैयार उदाहरण आज़माइए। हर भाषा की सटीकता अभी मापी नहीं गई है।" },
  LP_LANG_COL: { en: "Right family in the top 5, out of 8", hi: "सही परिवार शीर्ष 5 में, 8 में से" },
  LP_BATCH_TITLE: { en: "One worker or two hundred", hi: "एक कामगार या दो सौ" },
  LP_BATCH_BODY: { en: "Registration desks, NGOs and survey teams can paste a list or open a CSV file and get codes for every line at once. Lines the tool is unsure about are marked for a person to check.", hi: "पंजीकरण डेस्क, एनजीओ और सर्वे टीमें सूची चिपका सकती हैं या CSV फ़ाइल खोल सकती हैं और हर लाइन का कोड एक साथ पा सकती हैं। जिन लाइनों पर टूल को भरोसा नहीं है, उन्हें किसी व्यक्ति के जाँचने के लिए चिह्नित किया जाता है।" },
  LP_BATCH_LINK: { en: "Code many workers at once", hi: "एक साथ कई कामगारों का कोड" },
  BATCH_FAILED: { en: "The codes could not be found this time. Nothing was saved. Try again in a minute.", hi: "इस बार कोड नहीं मिल सके। कुछ भी सहेजा नहीं गया। एक मिनट बाद फिर कोशिश करें।" },
  BATCH_TOO_LONG: { en: "Some lines are longer than 500 characters. Shorten them and try again.", hi: "कुछ लाइनें 500 अक्षरों से लंबी हैं। उन्हें छोटा करके फिर कोशिश करें।" },
  LP_RESULTS_PENDING: { en: "No descriptions from real people have been labelled yet, so every number here says not measured.", hi: "अभी तक असली लोगों के किसी विवरण को लेबल नहीं किया गया है, इसलिए यहाँ हर आँकड़ा 'मापा नहीं गया' दिखाता है।" },
  TAG_ESHRAM: { en: "e-Shram", hi: "ई-श्रम" },
  TAG_ESHRAM_SR: { en: "On the e-Shram list as", hi: "ई-श्रम सूची में इस नाम से" },
  LANG_HI_LATN: { en: "Hindi, in Latin letters", hi: "हिंदी, रोमन अक्षरों में" },
  LANG_HI: { en: "Hindi", hi: "हिंदी" },
  LANG_EN: { en: "English", hi: "अंग्रेज़ी" },
  LANG_TA: { en: "Tamil", hi: "तमिल" },
  LANG_BN: { en: "Bengali", hi: "बांग्ला" },
  LANG_TE: { en: "Telugu", hi: "तेलुगु" },
  LANG_UR: { en: "Urdu", hi: "उर्दू" },
  LANG_MR: { en: "Marathi", hi: "मराठी" },
  LANG_GU: { en: "Gujarati", hi: "गुजराती" },
  LANG_KN: { en: "Kannada", hi: "कन्नड़" },
  LANG_OR: { en: "Odia", hi: "ओड़िया" },
  LANG_ML: { en: "Malayalam", hi: "मलयालम" },
  LANG_PA: { en: "Punjabi", hi: "पंजाबी" },
  MSG_SEARCH_FAILED: { en: "The search could not be completed. Try again in a minute.", hi: "खोज पूरी नहीं हो सकी। एक मिनट बाद फिर कोशिश करें।" },
  ESHRAM_LIST: { en: "e-Shram codes in this family", hi: "इस परिवार के ई-श्रम कोड" },
  ESHRAM_PICK: { en: "In code order. Pick the one that fits the work.", hi: "कोड के क्रम में। जो काम से मेल खाए, वह चुनें।" },
  ESHRAM_SHOW_ALL: { en: "Show all e-Shram codes", hi: "सभी ई-श्रम कोड दिखाएँ" },
  ESHRAM_SHOW_FEWER: { en: "Show fewer", hi: "कम दिखाएँ" },
  ESHRAM_NONE: { en: "No occupation in this family is on the e-Shram list.", hi: "इस परिवार का कोई व्यवसाय ई-श्रम सूची में नहीं है।" },
  BATCH_COL_ESHRAM: { en: "e-Shram codes in the family", hi: "परिवार के ई-श्रम कोड" },
  BTN_BATCH_EXAMPLE: { en: "Try with example lines", hi: "उदाहरण की पंक्तियों से आज़माएँ" },
  CHIPS_MORE: { en: "More examples", hi: "और उदाहरण" },
  CHIPS_FEWER: { en: "Fewer examples", hi: "कम उदाहरण" },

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
