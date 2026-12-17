"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { FamilyCode, OccupationCode } from "@/components/Code";
import { CheckIcon, CopyIcon, PrintIcon, WarningIcon } from "@/components/Icons";
import { PackList } from "@/components/OccupationRow";
import { occupation as fetchOccupation } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import type { OccupationRecord } from "@/lib/types";
import { fetchBrowse, type BrowseItem, type BrowseResponse } from "./browse";
import styles from "./browse.module.css";

const COPIED_MS = 2000;

function hrefFor(division: string | null, family: string | null): string {
  const params = new URLSearchParams();
  if (division) params.set("division", division);
  if (family) params.set("family", family);
  const query = params.toString();
  return `/browse/${query ? `?${query}` : ""}`;
}

/** One level of the list; failures and aborted requests leave it empty, as before. */
function useLevel(division: string | null, family: string | null, enabled: boolean): BrowseResponse | null {
  const [data, setData] = useState<BrowseResponse | null>(null);
  useEffect(() => {
    setData(null);
    if (!enabled) return;
    const controller = new AbortController();
    fetchBrowse(division, family, controller.signal)
      .then(setData)
      .catch(() => {});
    return () => controller.abort();
  }, [division, family, enabled]);
  return data;
}

/**
 * Division > Family > Occupation. The address holds the division and family (?division=, ?family=); on wide
 * screens every opened level stays visible as a column, on narrow screens only the deepest one is listed.
 * Picking an occupation opens its record beside (or below) the list.
 */
export function BrowseClient({ division, family }: { division: string | null; family: string | null }) {
  const { t, lang } = useI18n();
  const familyCode = family || null;
  const root = useLevel(null, null, true);
  const occupations = useLevel(null, familyCode, familyCode !== null);
  const divisionCode = familyCode ? (occupations?.trail[0]?.code ?? null) : division || null;
  const families = useLevel(divisionCode, null, divisionCode !== null);
  const [selected, setSelected] = useState<BrowseItem | null>(null);

  useEffect(() => setSelected(null), [familyCode]);

  const divisionStep = familyCode ? occupations?.trail[0] : families?.trail[0];
  const familyStep = occupations?.trail[1];
  const depth = familyCode ? 2 : divisionCode ? 1 : 0;
  const columns = 1 + (divisionCode ? 1 : 0) + (familyCode ? 1 : 0) + (selected ? 1 : 0);

  return (
    <main className={`container ${styles.main}`}>
      <h1 className={styles.heading}>{t("BTN_BROWSE")}</h1>
      {lang === "hi" && <p className={styles.enNote}>{t("BROWSE_EN_NOTE")}</p>}
      <nav aria-label={t("BTN_BROWSE")} className={styles.crumbs}>
        <ol>
          <li>
            {divisionStep ? (
              <Link href={hrefFor(null, null)} className={styles.crumbLink}>{t("BROWSE_ROOT")}</Link>
            ) : (
              <span aria-current="page" className={styles.crumbCurrent}>{t("BROWSE_ROOT")}</span>
            )}
          </li>
          {divisionStep && (
            <li>
              {familyStep ? (
                <Link href={hrefFor(divisionStep.code, null)} className={styles.crumbLink}>
                  <span className={styles.crumbCode}>{divisionStep.code}</span>
                  <span lang="en">{divisionStep.title}</span>
                </Link>
              ) : (
                <span aria-current="page" className={styles.crumbCurrent}>
                  <span className={styles.crumbCode}>{divisionStep.code}</span>
                  <span lang="en">{divisionStep.title}</span>
                </span>
              )}
            </li>
          )}
          {divisionStep && familyStep && (
            <li>
              {selected ? (
                <Link href={hrefFor(divisionStep.code, familyStep.code)} className={styles.crumbLink} onClick={() => setSelected(null)}>
                  <span className={styles.crumbCode}>{familyStep.code}</span>
                  <span lang="en">{familyStep.title}</span>
                </Link>
              ) : (
                <span aria-current="page" className={styles.crumbCurrent}>
                  <span className={styles.crumbCode}>{familyStep.code}</span>
                  <span lang="en">{familyStep.title}</span>
                </span>
              )}
            </li>
          )}
          {familyStep && selected && (
            <li>
              <span aria-current="page" className={styles.crumbCurrent}>
                <span className={styles.crumbCode}>{selected.code}</span>
                <span lang="en">{selected.title}</span>
              </span>
            </li>
          )}
        </ol>
      </nav>

      <div className={styles.board} data-columns={columns} data-depth={depth}>
        <section className={`${styles.col} ${depth === 0 ? styles.current : styles.ancestor}`} aria-labelledby="browse-divisions">
          <h2 id="browse-divisions" className={styles.colHead}>{t("BROWSE_ROOT")}</h2>
          {root && (
            <ul className={styles.list}>
              {root.items.map((item) => (
                <li key={item.code}>
                  <Link
                    href={hrefFor(item.code, null)}
                    className={styles.item}
                    aria-current={item.code === divisionCode ? "true" : undefined}
                  >
                    <span className={styles.digit}>{item.code}</span>
                    <span className={styles.text} lang="en">{item.title}</span>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </section>

        {divisionCode && (
          <section
            className={`${styles.col} ${depth === 1 ? styles.current : styles.siblings}`}
            aria-labelledby="browse-families"
          >
            <h2 id="browse-families" className={styles.colHead}>
              <span lang="en">{divisionStep?.title}</span>
            </h2>
            {families && (
              <ul className={styles.list}>
                {families.items.map((item) => (
                  <li key={item.code} className={item.code === familyCode ? styles.open : undefined}>
                    <Link
                      href={hrefFor(divisionCode, item.code)}
                      className={styles.item}
                      aria-current={item.code === familyCode ? "true" : undefined}
                    >
                      <span className={styles.codeSlot}>
                        <FamilyCode code={item.code} size="sm" />
                      </span>
                      <span className={styles.text} lang="en">{item.title}</span>
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </section>
        )}

        {familyCode && (
          <section className={`${styles.col} ${styles.current}`} aria-labelledby="browse-occupations">
            <h2 id="browse-occupations" className={styles.colHead}>
              <span>
                {familyStep && <span className={styles.headCode}>{familyStep.code}</span>}{" "}
                <span lang="en">{familyStep?.title}</span>
              </span>
            </h2>
            {occupations && (
              <ul className={styles.list}>
                {occupations.items.map((item) => (
                  <li key={item.code}>
                    <button
                      type="button"
                      className={styles.item}
                      aria-pressed={selected?.code === item.code}
                      onClick={() => setSelected(item)}
                    >
                      <span className={styles.codeSlot}>
                        <OccupationCode code={item.code} size="sm" />
                      </span>
                      <span className={styles.text} lang="en">{item.title}</span>
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </section>
        )}

        {selected && <OccupationDetail key={selected.code} item={selected} />}
      </div>
    </main>
  );
}

/** The picked occupation: code, title, division, the description as published, then Copy code and Print slip. */
function OccupationDetail({ item }: { item: BrowseItem }) {
  const { t } = useI18n();
  const [record, setRecord] = useState<OccupationRecord | null>(null);
  const [copied, setCopied] = useState(false);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    let current = true;
    fetchOccupation(item.code)
      .then((value) => {
        if (current) setRecord(value);
      })
      .catch(() => {});
    return () => {
      current = false;
    };
  }, [item.code]);

  useEffect(
    () => () => {
      if (timer.current) clearTimeout(timer.current);
    },
    [],
  );

  async function copy() {
    try {
      await navigator.clipboard.writeText(item.code);
      setCopied(true);
      if (timer.current) clearTimeout(timer.current);
      timer.current = setTimeout(() => setCopied(false), COPIED_MS);
    } catch {
      setCopied(false);
    }
  }

  return (
    <section className={styles.detail} aria-labelledby="browse-detail">
      <p>
        <OccupationCode code={item.code} size="lg" />
      </p>
      <h2 id="browse-detail" className={styles.detailTitle} lang="en">
        {item.title}
      </h2>
      {record && (
        <p className={styles.detailDivision}>
          (<span lang="en">{record.division_title}</span>)
        </p>
      )}
      {record?.is_catchall && (
        <p className={styles.tagLine}>
          <span className={styles.tag}>
            <WarningIcon size={18} className={styles.tagIcon} />
            <span>{t("TAG_CATCHALL")}</span>
          </span>
        </p>
      )}
      {record?.description && (
        <div className={styles.detailBody}>
          <p className={styles.description} lang="en">
            {record.description}
          </p>
        </div>
      )}
      {record && record.qp.length > 0 && <PackList packs={record.qp} />}
      <div className={styles.actions}>
        <button type="button" className={`${styles.btn} ${styles.sec}`} onClick={copy}>
          {copied ? <CheckIcon size={18} /> : <CopyIcon size={18} />}
          <span>{copied ? t("COPIED") : t("BTN_COPY")}</span>
        </button>
        <a
          href={`/slip/?${new URLSearchParams({ code: item.code }).toString()}`}
          target="_blank"
          rel="noopener"
          className={`${styles.btn} ${styles.quiet}`}
        >
          <PrintIcon size={18} />
          <span>{t("BTN_SLIP")}</span>
        </a>
      </div>
      <span className="visually-hidden" aria-live="polite">
        {copied ? t("COPIED") : ""}
      </span>
      <p className={styles.source}>{t("SRC_LINE")}</p>
    </section>
  );
}
