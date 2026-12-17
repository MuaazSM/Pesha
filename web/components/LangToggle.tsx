"use client";

import { useI18n } from "@/lib/i18n";
import type { Lang } from "@/lib/strings";
import { GlobeIcon } from "./Icons";
import styles from "./LangToggle.module.css";

// Language names stay in their own script in both languages, so they are not interface strings.
const OPTIONS: { lang: Lang; label: string }[] = [
  { lang: "en", label: "EN" },
  { lang: "hi", label: "हिं" },
];

/** The "EN | हिं" switch, behind a globe. Each button is lang-tagged with its own language. */
export function LangToggle() {
  const { lang, setLang } = useI18n();
  return (
    <div className={styles.toggle} role="group">
      <GlobeIcon size={18} className={styles.globe} />
      {OPTIONS.map((option, i) => (
        <span key={option.lang} className={styles.item}>
          {i > 0 && (
            <span className={styles.bar} aria-hidden="true">
              |
            </span>
          )}
          <button
            type="button"
            className={styles.button}
            lang={option.lang}
            aria-pressed={lang === option.lang}
            onClick={() => setLang(option.lang)}
          >
            {option.label}
          </button>
        </span>
      ))}
    </div>
  );
}
