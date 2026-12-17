"use client";

import { useEffect, useId, useRef, useState } from "react";
import { useI18n } from "@/lib/i18n";
import type { EshramCode } from "@/lib/types";
import { OccupationCode } from "./Code";
import { CheckIcon, ChevronIcon, CopyIcon } from "./Icons";
import styles from "./EshramBand.module.css";

const COPIED_MS = 2000;
const SHOWN = 3;

interface Props {
  /** Every e-Shram-listed occupation of the family, code ascending, as the API gives them. */
  codes: EshramCode[];
  /** Extra class from the card (e.g. rounded bottom corners when the band is the card's last visible part). */
  className?: string;
}

/**
 * Every occupation of the family on the e-Shram list, in code order: 8-digit code, NCO title, the e-Shram job
 * role as published, and Copy code. No code is picked; the first three show, the rest behind a text button.
 * Without any, a single muted line.
 */
export function EshramBand({ codes, className = "" }: Props) {
  const { t } = useI18n();
  const listId = useId();
  const [all, setAll] = useState(false);
  const [copied, setCopied] = useState<string | null>(null);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const key = codes.map((item) => item.code).join(",");

  useEffect(() => {
    setCopied(null);
    setAll(false);
  }, [key]);

  useEffect(
    () => () => {
      if (timer.current) clearTimeout(timer.current);
    },
    [],
  );

  if (codes.length === 0) {
    return (
      <div className={`${styles.band} ${styles.none} ${className}`}>
        <p className={styles.noneText}>{t("ESHRAM_NONE")}</p>
      </div>
    );
  }

  async function copy(code: string) {
    try {
      await navigator.clipboard.writeText(code);
      setCopied(code);
      if (timer.current) clearTimeout(timer.current);
      timer.current = setTimeout(() => setCopied(null), COPIED_MS);
    } catch {
      setCopied(null);
    }
  }

  const shown = all ? codes : codes.slice(0, SHOWN);
  const hasMore = codes.length > SHOWN;

  return (
    <div className={`${styles.band} ${className}`}>
      <p className={styles.label}>{t("ESHRAM_LIST")}</p>
      <p className={styles.note}>{t("ESHRAM_PICK")}</p>
      <ol className={styles.list} id={listId}>
        {shown.map((item, index) => {
          const codeId = `${listId}-${index}`;
          const done = copied === item.code;
          return (
            <li key={item.code} className={styles.row}>
              <span className={styles.code} id={codeId}>
                <OccupationCode code={item.code} />
              </span>
              <span className={styles.title} lang="en">
                {item.title}
              </span>
              <span className={styles.tag}>
                <span className={styles.es} aria-hidden="true">
                  <span className={styles.esLabel}>{t("TAG_ESHRAM")}</span>
                  <span className={styles.esName} lang="en">
                    {item.job_role}
                  </span>
                </span>
                <span className="visually-hidden">
                  {t("TAG_ESHRAM_SR")} <span lang="en">{item.job_role}</span>
                </span>
              </span>
              <button
                type="button"
                className={styles.copy}
                aria-describedby={codeId}
                onClick={() => copy(item.code)}
              >
                {done ? <CheckIcon size={16} /> : <CopyIcon size={16} />}
                <span>{done ? t("COPIED") : t("BTN_COPY")}</span>
              </button>
            </li>
          );
        })}
      </ol>
      {hasMore && (
        <button
          type="button"
          className={`${styles.toggle} ${all ? styles.toggleOpen : ""}`}
          aria-expanded={all}
          aria-controls={listId}
          onClick={() => setAll((value) => !value)}
        >
          {all ? t("ESHRAM_SHOW_FEWER") : t("ESHRAM_SHOW_ALL")}
          <ChevronIcon size={18} />
        </button>
      )}
      <span className="visually-hidden" aria-live="polite">
        {copied ? t("COPIED") : ""}
      </span>
    </div>
  );
}
