"use client";

import Link from "next/link";
import { LANGUAGE_EXAMPLES } from "@/lib/examples";
import { useI18n } from "@/lib/i18n";
import { searchHref } from "@/lib/links";
import { isStringKey } from "@/lib/strings";
import styles from "./Landing.module.css";

/** One prepared example per language, each opening the search. No numbers: per-language accuracy is not measured,
 *  and AI-written examples are never evidence. */
export function Languages() {
  const { t } = useI18n();
  return (
    <section className={styles.section} aria-labelledby="lang-title">
      <div className="container">
        <header className={styles.sectionHead}>
          <h2 id="lang-title" className={styles.h2}>
            {t("LP_LANG_TITLE")}
          </h2>
          <p className={styles.sectionSub}>{t("LP_LANG_SUB")}</p>
        </header>
        <ol className={styles.langList}>
          {LANGUAGE_EXAMPLES.map((example) => (
            <li key={example.key} className={styles.langRow}>
              <span className={styles.langName}>
                {isStringKey(example.key) ? t(example.key) : null}
                {example.native && (
                  <span className={styles.langNative} lang={example.lang} dir="auto">
                    {example.native}
                  </span>
                )}
              </span>
              <Link
                className={styles.langExample}
                href={searchHref(example.query)}
                lang={example.lang}
                dir={example.lang === "ur" ? "rtl" : "auto"}
              >
                {example.query}
              </Link>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}
