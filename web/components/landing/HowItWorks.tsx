"use client";

import Link from "next/link";
import { useI18n } from "@/lib/i18n";
import { type StringKey } from "@/lib/strings";
import { ArrowIcon } from "../Icons";
import styles from "./Landing.module.css";

const STEPS: StringKey[] = ["LP_HOW_1", "LP_HOW_2", "LP_HOW_3"];

export function HowItWorks() {
  const { t } = useI18n();
  return (
    <section className={styles.section} aria-labelledby="how-title">
      <div className="container">
        <header className={styles.sectionHead}>
          <h2 id="how-title" className={styles.h2}>
            {t("LP_HOW_TITLE")}
          </h2>
        </header>
        <ol className={styles.steps}>
          {STEPS.map((key, i) => (
            <li key={key} className={styles.step}>
              <span className={styles.stepNumber} aria-hidden="true">
                {i + 1}
              </span>
              <p className={styles.stepText}>{t(key)}</p>
            </li>
          ))}
        </ol>
        <Link className={`${styles.primary} ${styles.tryIt}`} href="/search/">
          <span>{t("LP_CTA")}</span>
          <ArrowIcon />
        </Link>
      </div>
    </section>
  );
}
