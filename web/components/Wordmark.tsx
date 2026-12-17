"use client";

import Link from "next/link";
import { useI18n } from "@/lib/i18n";
import { str } from "@/lib/strings";
import styles from "./Wordmark.module.css";

interface Props {
  /** Show the descriptor ("NCO occupation finder"); the footer leaves it out. */
  descriptor?: boolean;
  /** "sm" is the footer size. */
  size?: "md" | "sm";
  /** Put the descriptor on its own line under the name (the header). */
  stack?: boolean;
}

/** Typographic wordmark: "Pesha" (Plex Serif 600) beside "पेशा" (Plex Sans Devanagari 500), baseline-aligned,
 *  the descriptor behind a 1 px rule (on its own line below 768 px). No symbol. */
export function Wordmark({ descriptor = true, size = "md", stack = false }: Props) {
  const { t } = useI18n();
  return (
    <Link href="/" className={`${styles.wordmark} ${size === "sm" ? styles.sm : ""} ${stack ? styles.stack : ""}`}>
      <span className={styles.latin} lang="en">
        {str("APP_WORDMARK", "en")}
      </span>
      <span className={styles.deva} lang="hi">
        {str("APP_WORDMARK", "hi")}
      </span>
      {descriptor && <span className={styles.descriptor}>{t("APP_DESCRIPTOR")}</span>}
    </Link>
  );
}
