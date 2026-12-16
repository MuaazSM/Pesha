"use client";

import { useEffect, useId, useRef, useState } from "react";
import { occupation as fetchOccupation } from "@/lib/api";
import { langOf } from "@/lib/script";
import { t } from "@/lib/strings";
import type { OccupationHit, OccupationRecord } from "@/lib/types";
import { OccupationCode } from "./Code";
import { CheckIcon, ChevronIcon, CopyIcon } from "./Icons";
import styles from "./OccupationRow.module.css";

const COPIED_MS = 2000;

/** One occupation: code, official title, Copy code, and (if a description exists) an expand control. */
export function OccupationRow({ hit }: { hit: OccupationHit }) {
  const panelId = useId();
  const [open, setOpen] = useState(false);
  const [record, setRecord] = useState<OccupationRecord | null>(null);
  const [copied, setCopied] = useState(false);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => () => {
    if (timer.current) clearTimeout(timer.current);
  }, []);

  async function toggle() {
    const next = !open;
    setOpen(next);
    if (next && !record) {
      try {
        setRecord(await fetchOccupation(hit.code));
      } catch {
        setOpen(false);
      }
    }
  }

  async function copy() {
    try {
      await navigator.clipboard.writeText(hit.code);
      setCopied(true);
      if (timer.current) clearTimeout(timer.current);
      timer.current = setTimeout(() => setCopied(false), COPIED_MS);
    } catch {
      setCopied(false);
    }
  }

  const title = (
    <span className={styles.title} lang={langOf(hit.title)}>
      {hit.title}
    </span>
  );
  const expanded = open && record !== null;

  return (
    <li className={`${styles.row} ${expanded ? styles.isOpen : ""}`}>
      <div className={styles.line}>
        <OccupationCode code={hit.code} />
        {hit.has_description ? (
          <button
            type="button"
            className={styles.expand}
            aria-expanded={expanded}
            aria-controls={panelId}
            aria-busy={open && !record}
            onClick={toggle}
          >
            {title}
            <ChevronIcon className={styles.chevron} />
          </button>
        ) : (
          <span className={styles.static}>{title}</span>
        )}
        <button type="button" className={styles.copy} onClick={copy}>
          {copied ? <CheckIcon /> : <CopyIcon />}
          <span>{copied ? t("COPIED") : t("BTN_COPY")}</span>
        </button>
      </div>
      <span className="visually-hidden" aria-live="polite">
        {copied ? t("COPIED") : ""}
      </span>
      {hit.has_description && (
        <div id={panelId} className={styles.panel} data-open={expanded} hidden={!expanded}>
          <div className={styles.panelInner}>
            {record && (
              <>
                <p className={styles.description} lang={langOf(record.description)}>
                  {record.description}
                </p>
                <p className={styles.source}>{t("SRC_LINE")}</p>
              </>
            )}
          </div>
        </div>
      )}
    </li>
  );
}
