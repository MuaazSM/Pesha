import Link from "next/link";
import { str, t } from "@/lib/strings";
import styles from "./Wordmark.module.css";

/** Typographic wordmark: "Pesha" and "पेशा" side by side, the descriptor under both. No symbol. */
export function Wordmark() {
  return (
    <Link href="/" className={styles.wordmark}>
      <span className={styles.names}>
        <span className={styles.latin}>{t("APP_WORDMARK")}</span>
        <span className={styles.deva} lang="hi">
          {str("APP_WORDMARK", "hi")}
        </span>
      </span>
      <span className={styles.descriptor}>{t("APP_DESCRIPTOR")}</span>
    </Link>
  );
}
