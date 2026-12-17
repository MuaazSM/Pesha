import type { FamilyResult } from "@/lib/types";
import { FamilyCard } from "./FamilyCard";
import styles from "./ResultList.module.css";

interface Props {
  results: FamilyResult[];
  /** One line per family, no occupation rows (compare columns, landing). */
  compact?: boolean;
  /** The search was confident (state "ok"): the first card is marked and opens by itself. */
  confident?: boolean;
}

/** Family cards in rank order. Nothing is pre-selected; only a confident first result opens by itself. */
export function ResultList({ results, compact = false, confident = false }: Props) {
  return (
    <ol className={compact ? styles.compact : styles.list}>
      {results.map((result, i) => (
        <FamilyCard key={result.family_code} result={result} order={i} compact={compact} confident={confident} />
      ))}
    </ol>
  );
}
