"use client";

import { useI18n } from "@/lib/i18n";
import styles from "./Landing.module.css";

/** Cross-language section. Per-language accuracy is shown only from real, blind-labelled descriptions (E3);
 *  until those exist this section states the claim and says it is not measured. AI-written sets never count. */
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
      </div>
    </section>
  );
}
