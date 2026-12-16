"use client";

import { useI18n } from "@/lib/i18n";
import styles from "./Landing.module.css";


export function OneModel() {
  const { t } = useI18n();
  return (
    <section className={styles.section} aria-labelledby="onemodel-title">
      <div className="container">
        <div className={styles.oneModel}>
          <header className={styles.oneModelText}>
            <h2 id="onemodel-title" className={styles.h2}>
              {t("LP_ONEMODEL_TITLE")}
            </h2>
            <p className={styles.sectionSub}>{t("LP_ONEMODEL_BODY")}</p>
          </header>
        </div>
      </div>
    </section>
  );
}
