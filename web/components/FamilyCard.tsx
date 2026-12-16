"use client";

import type { CSSProperties } from "react";
import { useI18n } from "@/lib/i18n";
import type { FamilyResult } from "@/lib/types";
import { FamilyCode } from "./Code";
import { OccupationRow } from "./OccupationRow";
import styles from "./FamilyCard.module.css";

interface Props {
  result: FamilyResult;
  order: number;
  compact?: boolean;
}

const EVIDENCE_LABELS = {
  title: "EV_TITLE",
  desc: "EV_DESC",
  family: "EV_FAMILY",
  hi: "EV_HI",
  keyword: "EV_KEYWORD",
} as const;

/** A 4-digit family with its division and up to three occupations. The first card carries the accent rule. */
export function FamilyCard({ result, order, compact = false }: Props) {
  const { t } = useI18n();
  const { evidence } = result;
  const style = { "--i": order } as CSSProperties;
  return (
    <li className={`${styles.card} ${order === 0 ? styles.first : ""} ${compact ? styles.compact : ""}`} style={style}>
      <div className={styles.head}>
        <FamilyCode code={result.family_code} />
        <div className={styles.titles}>
          <h3 className={styles.title} lang="en">
            {result.family_title}
          </h3>
          <p className={styles.division} lang="en">
            {result.division_title}
          </p>
          {result.is_catchall && <p className={styles.tag}>{t("TAG_CATCHALL")}</p>}
          <p className={styles.evidence}>
            <span className={styles.evidenceLabel}>{t(EVIDENCE_LABELS[evidence.view])}</span>
            <span className={styles.evidenceText} lang={evidence.view === "hi" ? "hi" : "en"}>
              {evidence.text}
            </span>
          </p>
        </div>
      </div>
      {!compact && result.occupations.length > 0 && (
        <ul className={styles.occupations}>
          {result.occupations.map((hit) => (
            <OccupationRow key={hit.code} hit={hit} />
          ))}
        </ul>
      )}
    </li>
  );
}
