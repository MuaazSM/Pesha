"use client";

import { useEffect, useId, useRef, useState } from "react";
import { useI18n } from "@/lib/i18n";
import type { EshramBest } from "@/lib/types";
import { OccupationCode } from "./Code";
import { CheckIcon, CopyIcon } from "./Icons";
import styles from "./EshramBand.module.css";

const COPIED_MS = 2000;

interface Props {
  best: EshramBest | null;
  /** Extra class from the card (e.g. rounded bottom corners when the band is the card's last visible part). */
  className?: string;
}

/**
 * The family's closest occupation on the e-Shram list: label, 8-digit code, NCO title and the e-Shram job role
 * as published, and Copy code. Without one, a single muted line.
 */
export function EshramBand({ best, className = "" }: Props) {
  const { t } = useI18n();
  const labelId = useId();
  const codeId = useId();
  const [copied, setCopied] = useState(false);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => setCopied(false), [best?.code]);

  useEffect(
    () => () => {
      if (timer.current) clearTimeout(timer.current);
    },
    [],
  );

  if (!best) {
    return (
      <div className={`${styles.band} ${styles.none} ${className}`}>
        <p className={styles.noneText}>{t("ESHRAM_NONE")}</p>
      </div>
    );
  }

  const code = best.code;

  async function copy() {
    try {
      await navigator.clipboard.writeText(code);
      setCopied(true);
      if (timer.current) clearTimeout(timer.current);
      timer.current = setTimeout(() => setCopied(false), COPIED_MS);
    } catch {
      setCopied(false);
    }
  }

  return (
    <div className={`${styles.band} ${className}`}>
      <p className={styles.label} id={labelId}>
        {t("ESHRAM_BEST")}
      </p>
      <div className={styles.row}>
        <span className={styles.code} id={codeId}>
          <OccupationCode code={code} />
        </span>
        <span className={styles.title} lang="en">
          {best.title}
        </span>
        <span className={styles.tag}>
          <span className={styles.es} aria-hidden="true">
            <span className={styles.esLabel}>{t("TAG_ESHRAM")}</span>
            <span className={styles.esName} lang="en">
              {best.job_role}
            </span>
          </span>
          <span className="visually-hidden">
            {t("TAG_ESHRAM_SR")} <span lang="en">{best.job_role}</span>
          </span>
        </span>
        <button type="button" className={styles.copy} aria-describedby={`${labelId} ${codeId}`} onClick={copy}>
          {copied ? <CheckIcon size={18} /> : <CopyIcon size={18} />}
          <span>{copied ? t("COPIED") : t("BTN_COPY")}</span>
        </button>
      </div>
      <span className="visually-hidden" aria-live="polite">
        {copied ? t("COPIED") : ""}
      </span>
    </div>
  );
}
