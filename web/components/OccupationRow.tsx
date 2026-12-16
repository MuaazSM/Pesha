"use client";

import Link from "next/link";
import { useEffect, useId, useRef, useState } from "react";
import { confirm as confirmChoice, occupation as fetchOccupation, related as fetchRelated } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import type { OccupationHit, OccupationRecord, QualificationPack, RelatedFamily } from "@/lib/types";
import { FamilyCode, OccupationCode } from "./Code";
import { CheckIcon, ChevronIcon, CopyIcon } from "./Icons";
import styles from "./OccupationRow.module.css";

const COPIED_MS = 2000;
const CONFIRMED_MS = 3000;

/** The worker slip for one occupation; the search words travel along when there are some. */
function slipHref(code: string, q: string): string {
  const params = new URLSearchParams({ code });
  if (q.trim()) params.set("q", q);
  return `/slip/?${params.toString()}`;
}

/** The `q` of the page the row is on (the search box text), read when the slip link is used. */
function currentQuery(): string {
  return new URLSearchParams(window.location.search).get("q") ?? "";
}

/** The values of one pack as published, in the order reference, name, level; a missing level is left out. */
function packLine(pack: QualificationPack): string {
  return [pack.qp_nos_reference, pack.qp_nos_name, pack.nsqf_level]
    .filter((value): value is string => Boolean(value))
    .join(" · ");
}

/** One occupation: code, official title, Copy code, Print slip, and (if a description exists) an expand control. */
export function OccupationRow({ hit }: { hit: OccupationHit }) {
  const { t } = useI18n();
  const panelId = useId();
  const [open, setOpen] = useState(false);
  const [record, setRecord] = useState<OccupationRecord | null>(null);
  const [relatedFamilies, setRelatedFamilies] = useState<RelatedFamily[]>([]);
  const [copied, setCopied] = useState(false);
  const [confirmed, setConfirmed] = useState(false);
  const [hasQuery, setHasQuery] = useState(false);
  const [slip, setSlip] = useState(() => slipHref(hit.code, ""));
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const confirmTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    const q = currentQuery();
    setSlip(slipHref(hit.code, q));
    setHasQuery(q.trim().length > 0);
    setConfirmed(false);
  }, [hit.code]);

  useEffect(() => () => {
    if (timer.current) clearTimeout(timer.current);
    if (confirmTimer.current) clearTimeout(confirmTimer.current);
  }, []);

  async function toggle() {
    const next = !open;
    setOpen(next);
    if (next && !record) {
      try {
        const loaded = await fetchOccupation(hit.code);
        setRecord(loaded);
        void loadRelated(loaded.family_code);
      } catch {
        setOpen(false);
      }
    }
  }

  /** Related families are an extra: a failure shows nothing. */
  async function loadRelated(familyCode: string) {
    try {
      setRelatedFamilies((await fetchRelated(familyCode)).related);
    } catch {
      setRelatedFamilies([]);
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

  async function confirm() {
    try {
      await confirmChoice({ q: currentQuery(), code: hit.code });
    } catch {
      return;
    }
    setConfirmed(true);
    if (confirmTimer.current) clearTimeout(confirmTimer.current);
    confirmTimer.current = setTimeout(() => setConfirmed(false), CONFIRMED_MS);
  }

  const title = (
    <span className={styles.title} lang="en">
      {hit.title}
    </span>
  );
  const expanded = open && record !== null;

  return (
    <li className={`${styles.row} ${expanded ? styles.isOpen : ""}`}>
      <div className={styles.line}>
        <OccupationCode code={hit.code} />
        <div className={styles.main}>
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
          {hit.is_catchall && <span className={styles.tag}>{t("TAG_CATCHALL")}</span>}
        </div>
        <button type="button" className={styles.copy} onClick={copy}>
          {copied ? <CheckIcon /> : <CopyIcon />}
          <span>{copied ? t("COPIED") : t("BTN_COPY")}</span>
        </button>
        {hasQuery && (
          <button type="button" className={styles.confirm} onClick={confirm} disabled={confirmed}>
            {confirmed && <CheckIcon />}
            <span>{confirmed ? t("CONFIRMED") : t("BTN_CONFIRM")}</span>
          </button>
        )}
        <a
          href={slip}
          target="_blank"
          rel="noopener"
          className={styles.slip}
          onClick={(event) => {
            event.currentTarget.href = slipHref(hit.code, currentQuery());
          }}
        >
          {t("BTN_SLIP")}
        </a>
      </div>
      <span className="visually-hidden" aria-live="polite">
        {copied ? t("COPIED") : confirmed ? t("CONFIRMED") : ""}
      </span>
      {hit.has_description && (
        <div id={panelId} className={styles.panel} data-open={expanded} hidden={!expanded}>
          <div className={styles.panelInner}>
            {record && (
              <>
                <p className={styles.description} lang="en">
                  {record.description}
                </p>
                <p className={styles.source}>{t("SRC_LINE")}</p>
                {record.qp.length > 0 && (
                  <section className={styles.packs}>
                    <h4 className={styles.packsHead}>{t("QP_HEAD")}</h4>
                    <p className={styles.sectionNote}>{t("QP_NOTE")}</p>
                    <ul className={styles.packList}>
                      {record.qp.map((pack, index) => (
                        <li key={index} lang="en">
                          {packLine(pack)}
                        </li>
                      ))}
                    </ul>
                  </section>
                )}
                {relatedFamilies.length > 0 && (
                  <section className={styles.related}>
                    <h4 className={styles.packsHead}>{t("RELATED_HEAD")}</h4>
                    <p className={styles.sectionNote}>{t("RELATED_NOTE")}</p>
                    <ul className={styles.relatedList}>
                      {relatedFamilies.map((family) => (
                        <li key={family.family_code}>
                          <Link href={`/browse/?family=${encodeURIComponent(family.family_code)}`} className={styles.relatedLink}>
                            <FamilyCode code={family.family_code} />
                            <span lang="en">{family.family_title}</span>
                          </Link>
                        </li>
                      ))}
                    </ul>
                  </section>
                )}
              </>
            )}
          </div>
        </div>
      )}
    </li>
  );
}
