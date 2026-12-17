"use client";

import Link from "next/link";
import { useI18n } from "@/lib/i18n";
import { ArrowIcon } from "../Icons";
import styles from "./Landing.module.css";

/** Pointer to the batch page. No sample table: the landing page shows no batch output it did not run live. */
export function BatchTeaser() {
  const { t } = useI18n();
  return (
    <section className={`${styles.section} ${styles.band}`} aria-labelledby="batch-title">
      <div className="container">
        <div className={styles.batch}>
          <h2 id="batch-title" className={styles.h2}>
            {t("LP_BATCH_TITLE")}
          </h2>
          <p className={styles.sectionSub}>{t("LP_BATCH_BODY")}</p>
          <Link className={styles.textLink} href="/batch/">
            <span>{t("LP_BATCH_LINK")}</span>
            <ArrowIcon />
          </Link>
        </div>
      </div>
    </section>
  );
}
