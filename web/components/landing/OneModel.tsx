"use client";

import { useI18n } from "@/lib/i18n";
import styles from "./Landing.module.css";

export function OneModel() {
  const { t } = useI18n();
  return (
    <section className={`${styles.section} ${styles.inkBand}`} aria-labelledby="onemodel-title">
      <div className="container">
        <div className={styles.oneModel}>
          <h2 id="onemodel-title" className={`${styles.h2} ${styles.onInk}`}>
            {t("LP_ONEMODEL_TITLE")}
          </h2>
          <p className={styles.oneModelBody}>{t("LP_ONEMODEL_BODY")}</p>
        </div>
      </div>
    </section>
  );
}
