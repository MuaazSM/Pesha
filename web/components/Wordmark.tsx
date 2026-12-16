"use client";

import Link from "next/link";
import { useI18n } from "@/lib/i18n";
import { str } from "@/lib/strings";
import styles from "./Wordmark.module.css";

/** Typographic wordmark: "Pesha" and "पेशा" side by side, the descriptor under both. No symbol. */
export function Wordmark() {
  const { t } = useI18n();
  return (
    <Link href="/" className={styles.wordmark}>
      <span className={styles.names}>
        <span className={styles.latin} lang="en">
          {str("APP_WORDMARK", "en")}
        </span>
        <span className={styles.deva} lang="hi">
          {str("APP_WORDMARK", "hi")}
        </span>
      </span>
      <span className={styles.descriptor}>{t("APP_DESCRIPTOR")}</span>
    </Link>
  );
}
