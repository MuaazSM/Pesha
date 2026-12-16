"use client";

import { useI18n } from "@/lib/i18n";
import type { FamilyResult } from "@/lib/types";
import { ResultList } from "./ResultList";
import styles from "./CompareColumns.module.css";

interface Props {
  keyword: FamilyResult[];
  meaning: FamilyResult[];
  compact?: boolean;
  headingLevel?: "h2" | "h3";
}

/** Keyword search beside meaning search. On narrow screens the meaning column comes first. */
export function CompareColumns({ keyword, meaning, compact = false, headingLevel = "h2" }: Props) {
  const { t } = useI18n();
  const Heading = headingLevel;
  return (
    <div className={styles.columns}>
      <section className={`${styles.column} ${styles.meaning}`}>
        <Heading className={styles.heading}>{t("COL_MEANING")}</Heading>
        <ResultList results={meaning} compact={compact} />
      </section>
      <section className={`${styles.column} ${styles.keyword}`}>
        <Heading className={styles.heading}>{t("COL_KEYWORD")}</Heading>
        <ResultList results={keyword} compact={compact} />
      </section>
    </div>
  );
}
