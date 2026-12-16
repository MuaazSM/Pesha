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

/** One fixed-string notice line. Tone is a left rule plus background; the words carry the meaning. */
export function Notice({ message }: { message: StringKey }) {
  const { t } = useI18n();
  return (
    <p className={`${styles.notice} ${TONE[message] ?? styles.neutral}`} role="status">
      {t(message)}
    </p>
  );
}
