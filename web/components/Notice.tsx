"use client";

import { useI18n } from "@/lib/i18n";
import { type StringKey } from "@/lib/strings";
import styles from "./Notice.module.css";

const TONE: Partial<Record<StringKey, string>> = {
  MSG_LOW: styles.caution,
  MSG_DEGRADED: styles.degraded,
  MSG_LOADING: styles.degraded,
  MSG_UNMEASURED: styles.degraded,
  MSG_BUSY: styles.error,
};

/** The states that point to the list: a search that may not fit, or one that cannot use meaning search. */
const BROWSE_LINK = new Set<StringKey>(["MSG_LOW", "MSG_DEGRADED", "MSG_LOADING"]);

/** One fixed-string notice line. Tone is a left rule plus background; the words carry the meaning. */
export function Notice({ message }: { message: StringKey }) {
  const { t } = useI18n();
  return (
    <p className={`${styles.notice} ${TONE[message] ?? styles.neutral}`} role="status">
      {t(message)}
      {BROWSE_LINK.has(message) && (
        <>
          {" "}
          <a href="/browse/" className={styles.browse}>
            {t("BTN_BROWSE")}
          </a>
        </>
      )}
    </p>
  );
}
