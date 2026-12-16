import type { CSSProperties } from "react";
import type { FamilyResult } from "@/lib/types";
import { FamilyCode } from "./Code";
import { OccupationRow } from "./OccupationRow";
import styles from "./FamilyCard.module.css";

interface Props {
  result: FamilyResult;
  order: number;
  compact?: boolean;
}

/** A 4-digit family with its division and up to three occupations. The first card carries the accent rule. */
export function FamilyCard({ result, order, compact = false }: Props) {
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
