import type { FamilyResult } from "@/lib/types";
import { FamilyCard } from "./FamilyCard";
import styles from "./ResultList.module.css";

/** Five family cards in rank order. Nothing is pre-selected. */
export function ResultList({ results, compact = false }: { results: FamilyResult[]; compact?: boolean }) {
  return (
    <ol className={styles.list}>
      {results.map((result, i) => (
        <FamilyCard key={result.family_code} result={result} order={i} compact={compact} />
      ))}
    </ol>
  );
}
