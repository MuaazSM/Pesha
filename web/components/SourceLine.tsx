"use client";

import { useI18n } from "@/lib/i18n";
import { type StringKey } from "@/lib/strings";
import type { EmbedSource } from "@/lib/types";
import { InfoIcon, SlashCircleIcon } from "./Icons";
import styles from "./SourceLine.module.css";

// embed_source -> the fixed answer-source line. The server has no local model, so "local" has no line.
const SOURCE_KEY: Partial<Record<EmbedSource, StringKey>> = {
  api: "SRC_API",
  cache: "SRC_CACHE",
  none: "SRC_KEYWORD",
};

/** "Answered with …": which path produced the answer. Model paths get an ink info mark; keyword-only a slashed circle.
 *  `rule` (default true) draws the hairline above it. */
export function SourceLine({ source, rule = true }: { source: EmbedSource; rule?: boolean }) {
  const { t } = useI18n();
  const key = SOURCE_KEY[source];
  if (!key) return null;
  const modelUsed = source !== "none";
  return (
    <p className={`${styles.source} ${rule ? styles.rule : ""}`}>
      {modelUsed ? (
        <InfoIcon size={18} className={`${styles.icon} ${styles.model}`} />
      ) : (
        <SlashCircleIcon size={18} className={styles.icon} />
      )}
      <span className={styles.text}>{t(key)}</span>
    </p>
  );
}
