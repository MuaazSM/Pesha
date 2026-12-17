"use client";

import type { ComponentType, SVGProps } from "react";
import { useI18n } from "@/lib/i18n";
import { type StringKey } from "@/lib/strings";
import { ClockIcon, InfoIcon, PauseIcon, PencilIcon, SlashCircleIcon, WarningIcon } from "./Icons";
import styles from "./Notice.module.css";

/** Notice states. Each has an icon and words; colour is never the only signal.
 *  low, busy, unmeasured: amber · degraded, loading: slate (loading adds a bar) · empty: neutral · error: brick. */
export type NoticeTone = "low" | "degraded" | "loading" | "empty" | "busy" | "unmeasured" | "error";

const TONE_OF: Partial<Record<StringKey, NoticeTone>> = {
  MSG_LOW: "low",
  MSG_DEGRADED: "degraded",
  MSG_LOADING: "loading",
  MSG_EMPTY: "empty",
  MSG_BUSY: "busy",
  MSG_UNMEASURED: "unmeasured",
  BATCH_TOO_MANY: "low",
  BATCH_FAILED: "error",
  BATCH_TOO_LONG: "error",
  MSG_SEARCH_FAILED: "error",
};

const CLASS: Record<NoticeTone, string> = {
  low: styles.caution,
  busy: styles.caution,
  unmeasured: styles.caution,
  degraded: styles.degraded,
  loading: styles.degraded,
  empty: styles.neutral,
  error: styles.error,
};

const ICON: Record<NoticeTone, ComponentType<SVGProps<SVGSVGElement>>> = {
  low: WarningIcon,
  busy: PauseIcon,
  unmeasured: InfoIcon,
  degraded: SlashCircleIcon,
  loading: ClockIcon,
  empty: PencilIcon,
  error: WarningIcon,
};

/** The states that point to the list: a search that may not fit, or one that cannot use meaning search. */
const BROWSE_LINK = new Set<StringKey>(["MSG_LOW", "MSG_DEGRADED", "MSG_LOADING"]);

interface Props {
  message: StringKey;
  /** Overrides the tone the message implies. "error" announces itself (role="alert"). */
  tone?: NoticeTone;
  /** Force role="alert" (interrupting) instead of role="status". Defaults to true for the error tone. */
  alert?: boolean;
  /** Show or hide the "Browse the list" link; defaults to the message's own rule. */
  browseLink?: boolean;
}

/** One fixed-string notice: icon, words, and for loading an indeterminate bar. */
export function Notice({ message, tone, alert, browseLink }: Props) {
  const { t } = useI18n();
  const resolved: NoticeTone = tone ?? TONE_OF[message] ?? "empty";
  const Icon = ICON[resolved];
  const role = (alert ?? resolved === "error") ? "alert" : "status";
  const showBrowse = browseLink ?? BROWSE_LINK.has(message);
  return (
    <div className={`${styles.notice} ${CLASS[resolved]}`} role={role}>
      <Icon className={styles.icon} />
      <div className={styles.body}>
        <p>
          {t(message)}
          {showBrowse && (
            <>
              {" "}
              <a href="/browse/" className={styles.browse}>
                {t("BTN_BROWSE")}
              </a>
            </>
          )}
        </p>
        {resolved === "loading" && (
          <div className={styles.progress} aria-hidden="true">
            <span />
          </div>
        )}
      </div>
    </div>
  );
}
