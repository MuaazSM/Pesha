"use client";

import { useI18n } from "@/lib/i18n";
import styles from "./Landing.module.css";

/** Pointer to the batch page. */
export function BatchTeaser() {
  const { t } = useI18n();
  return (
    <section className={styles.section} aria-labelledby="batch-title">
      <div className="container">
        <div className={styles.batch}>
          <h2 id="batch-title" className={styles.h2}>
            {t("LP_BATCH_TITLE")}
          </h2>
          <p className={styles.sectionSub}>{t("LP_BATCH_BODY")}</p>
          <a className={styles.secondary} href="/batch/">
            {t("LP_BATCH_LINK")}
          </a>
        </div>
      </div>
    </section>
  );
}
