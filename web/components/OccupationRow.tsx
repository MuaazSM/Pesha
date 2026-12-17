"use client";

import Link from "next/link";
import { useEffect, useId, useRef, useState } from "react";
import { confirm as confirmChoice, occupation as fetchOccupation, related as fetchRelated } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import type { OccupationHit, OccupationRecord, QualificationPack, RelatedFamily } from "@/lib/types";
import { FamilyCode, OccupationCode } from "./Code";
import { CheckIcon, ChevronIcon, ChevronRightIcon, CopyIcon, PrintIcon, WarningIcon } from "./Icons";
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

interface Props {
  hit: OccupationHit;
  /** Show related families inside the expanded description (Browse). A family card shows them itself. */
  showRelated?: boolean;
  /** Draw Confirm as the primary action (first occupation of the confident first result). */
  primary?: boolean;
}

/**
 * One occupation: 8-digit code, official title, e-Shram and catch-all tags on their own lines, then Copy code,
 * Confirm this occupation and Print slip. If a description exists, the title expands it, as published.
 */
export function OccupationRow({ hit, showRelated = true, primary = false }: Props) {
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

  useEffect(
    () => () => {
      if (timer.current) clearTimeout(timer.current);
      if (confirmTimer.current) clearTimeout(confirmTimer.current);
    },
    [],
  );

  async function toggle() {
    const next = !open;
    setOpen(next);
    if (next && !record) {
      try {
        const loaded = await fetchOccupation(hit.code);
        setRecord(loaded);
        if (showRelated) void loadRelated(loaded.family_code);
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
  const eshram = hit.eshram ?? null;

  return (
    <li className={`${styles.row} ${expanded ? styles.isOpen : ""}`}>
      <div className={styles.grid}>
        <span className={styles.code}>
          <OccupationCode code={hit.code} />
        </span>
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
            <p className={styles.static}>{title}</p>
          )}

          {eshram && (
            <p className={styles.tagLine}>
              <span className={styles.es} aria-hidden="true">
                <span className={styles.esLabel}>{t("TAG_ESHRAM")}</span>
                <span className={styles.esName} lang="en">
                  {eshram.job_role}
                </span>
              </span>
              <span className="visually-hidden">
                {t("TAG_ESHRAM_SR")} <span lang="en">{eshram.job_role}</span>
              </span>
            </p>
          )}
          {hit.is_catchall && (
            <p className={styles.tagLine}>
              <span className={styles.tag}>
                <WarningIcon size={18} className={styles.tagIcon} />
                <span>{t("TAG_CATCHALL")}</span>
              </span>
            </p>
          )}

          <div className={`${styles.actions} ${confirmed ? styles.actionsDone : ""}`}>
            <button type="button" className={`${styles.btn} ${styles.sec}`} onClick={copy}>
              {copied ? <CheckIcon size={18} /> : <CopyIcon size={18} />}
              <span>{copied ? t("COPIED") : t("BTN_COPY")}</span>
            </button>
            {hasQuery && !confirmed && (
              <button
                type="button"
                className={`${styles.btn} ${primary ? styles.pri : styles.sec}`}
                onClick={confirm}
              >
                <span>{t("BTN_CONFIRM")}</span>
              </button>
            )}
            <div className={styles.slipGroup}>
              {confirmed && (
                <span className={styles.done}>
                  <CheckIcon size={18} />
                  <span>{t("CONFIRMED")}</span>
                </span>
              )}
              <a
                href={slip}
                target="_blank"
                rel="noopener"
                className={`${styles.btn} ${styles.quiet}`}
                onClick={(event) => {
                  event.currentTarget.href = slipHref(hit.code, currentQuery());
                }}
              >
                <PrintIcon size={18} />
                <span>{t("BTN_SLIP")}</span>
              </a>
            </div>
          </div>

          <span className="visually-hidden" aria-live="polite">
            {copied ? t("COPIED") : confirmed ? t("CONFIRMED") : ""}
          </span>

          {hit.has_description && (
            <div id={panelId} className={styles.panel} hidden={!expanded}>
              {record && (
                <>
                  <p className={styles.description} lang="en">
                    {record.description}
                  </p>
                  {record.qp.length > 0 && <PackList packs={record.qp} />}
                  {showRelated && relatedFamilies.length > 0 && <RelatedList families={relatedFamilies} />}
                  <p className={styles.source}>{t("SRC_LINE")}</p>
                </>
              )}
            </div>
          )}
        </div>
      </div>
    </li>
  );
}

/** The values of one pack after its reference, as published: name, then level; a missing level is left out. */
function packText(pack: QualificationPack): string {
  return [pack.qp_nos_name, pack.nsqf_level].filter((value): value is string => Boolean(value)).join(" · ");
}

/** Qualification packs (NSQF) of one occupation, as published. */
export function PackList({ packs }: { packs: QualificationPack[] }) {
  const { t } = useI18n();
  return (
    <section className={styles.block}>
      <h4 className={styles.label}>{t("QP_HEAD")}</h4>
      <p className={styles.note}>{t("QP_NOTE")}</p>
      <ul className={styles.packList}>
        {packs.map((pack, index) => (
          <li key={index} className={styles.pack} lang="en">
            {pack.qp_nos_reference && <span className={styles.packRef}>{pack.qp_nos_reference}</span>}
            <span className={styles.packName}>{packText(pack)}</span>
          </li>
        ))}
      </ul>
    </section>
  );
}

/** Related occupation families, nearest first; each opens the family in Browse. */
export function RelatedList({ families }: { families: RelatedFamily[] }) {
  const { t } = useI18n();
  return (
    <section className={styles.block}>
      <h4 className={styles.label}>{t("RELATED_HEAD")}</h4>
      <p className={styles.note}>{t("RELATED_NOTE")}</p>
      <ul className={styles.relatedList}>
        {families.map((family) => (
          <li key={family.family_code}>
            <Link href={`/browse/?family=${encodeURIComponent(family.family_code)}`} className={styles.relatedLink}>
              <FamilyCode code={family.family_code} />
              <span className={styles.relatedTitle} lang="en">
                {family.family_title}
              </span>
              <ChevronRightIcon size={18} className={styles.relatedChevron} />
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
