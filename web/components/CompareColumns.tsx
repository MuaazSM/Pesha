"use client";

import { useI18n } from "@/lib/i18n";
import type { EmbedSource, FamilyResult } from "@/lib/types";
import { ResultList } from "./ResultList";
import { SourceLine } from "./SourceLine";
import styles from "./CompareColumns.module.css";

interface Props {
  keyword: FamilyResult[];
  meaning: FamilyResult[];
  compact?: boolean;
  headingLevel?: "h2" | "h3";
  /** When given, each column ends with its answer-source line: keyword search used no model. */
  meaningSource?: EmbedSource;
  /** The meaning search was confident (state "ok"): its first result is marked. */
  confident?: boolean;
}

/** Keyword search beside meaning search (keyword left from 1024 px). On narrow screens meaning comes first. */
export function CompareColumns({
  keyword,
  meaning,
  compact = false,
  headingLevel = "h2",
  meaningSource,
  confident = false,
}: Props) {
  const { t } = useI18n();
  const Heading = headingLevel;
  return (
    <div className={styles.columns}>
      <section className={`${styles.column} ${styles.meaning}`}>
        <Heading className={styles.heading}>
          <span className={styles.swatch} aria-hidden="true" />
          <span>{t("COL_MEANING")}</span>
        </Heading>
        <ResultList results={meaning} compact={compact} confident={confident} />
        {meaningSource && <SourceLine source={meaningSource} />}
      </section>
      <section className={`${styles.column} ${styles.keyword}`}>
        <Heading className={styles.heading}>
          <span className={styles.swatch} aria-hidden="true" />
          <span>{t("COL_KEYWORD")}</span>
        </Heading>
        <ResultList results={keyword} compact={compact} />
        {meaningSource && <SourceLine source="none" />}
      </section>
    </div>
  );
}
