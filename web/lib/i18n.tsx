"use client";

// Interface language: English or Hindi. A small context holds the choice, `t(key)` reads the matching
// column of lib/strings.ts, the choice is kept in localStorage, and <html lang> follows it.
// Official titles and descriptions are never translated: components mark them lang="en".

import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { langOf } from "./script";
import { str, type Lang, type StringKey } from "./strings";

const STORAGE_KEY = "pesha.lang";

interface I18n {
  lang: Lang;
  setLang: (lang: Lang) => void;
  t: (key: StringKey) => string;
}

const I18nContext = createContext<I18n>({ lang: "en", setLang: () => {}, t: (key) => str(key, "en") });

function readStoredLang(): Lang | null {
  try {
    const value = window.localStorage.getItem(STORAGE_KEY);
    return value === "en" || value === "hi" ? value : null;
  } catch {
    return null;
  }
}

function storeLang(lang: Lang): void {
  try {
    window.localStorage.setItem(STORAGE_KEY, lang);
  } catch {
    // Storage may be blocked; the choice then lasts for this visit only.
  }
}

export function LangProvider({ children }: { children: ReactNode }) {
  // The static pages are built in English, so the first render is English; a stored choice applies after mount.
  const [lang, setLangState] = useState<Lang>("en");

  useEffect(() => {
    const stored = readStoredLang();
    if (stored) setLangState(stored);
  }, []);

  useEffect(() => {
    document.documentElement.lang = lang;
    document.title = str("APP_NAME", lang);
  }, [lang]);

  const setLang = useCallback((next: Lang) => {
    setLangState(next);
    storeLang(next);
  }, []);

  const value = useMemo<I18n>(() => ({ lang, setLang, t: (key) => str(key, lang) }), [lang, setLang]);
  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

/** The language, its setter, and `t(key)` for the current language. */
export function useI18n(): I18n {
  return useContext(I18nContext);
}

/** `lang` attribute for text a person typed or an example query: the Indian script it uses, otherwise "en". */
export function textLang(text: string): string | undefined {
  return langOf(text) ?? (text.trim() ? "en" : undefined);
}
