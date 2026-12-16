"use client";

import { useI18n } from "@/lib/i18n";
import { type StringKey } from "@/lib/strings";
import type { EmbedSource } from "@/lib/types";
import styles from "./SourceLine.module.css";

// embed_source -> the fixed answer-source line. The server has no local model, so "local" has no line.
const SOURCE_KEY: Partial<Record<EmbedSource, StringKey>> = {
  api: "SRC_API",
  cache: "SRC_CACHE",
  none: "SRC_KEYWORD",
};

export function SourceLine({ source }: { source: EmbedSource }) {
  const { t } = useI18n();
  const key = SOURCE_KEY[source];
  if (!key) return null;
  return <p className={styles.source}>{t(key)}</p>;
}
