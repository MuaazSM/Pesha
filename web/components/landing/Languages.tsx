"use client";

import { useEffect, useState } from "react";
import { evalReport } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import type { EvalReport, HitMetrics, SystemKey } from "@/lib/types";
import styles from "./Landing.module.css";

/** S2 Hit@5 per language for the tool ("full") and keyword search ("bm25"), straight from /api/eval.
 *  Language names and system names are the report's own labels; without S2 only "not measured" shows. */
export function Languages() {
  const { t } = useI18n();
  const [report, setReport] = useState<EvalReport | null>(null);

  useEffect(() => {
    let live = true;
    evalReport()
      .then((r) => live && setReport(r))
      .catch(() => live && setReport(null));
    return () => {
      live = false;
    };
  }, []);

  const s2 = report?.sets?.s2;
  const byLanguage = s2 && s2.status === "run" ? s2.by_language : undefined;
  const labels = report?.labels;
  const codes = byLanguage ? Object.keys(byLanguage) : [];
  const shown = labels?.systems && codes.length > 0;

  return (
    <section className={styles.section} aria-labelledby="lang-title">
      <div className="container">
        <header className={styles.sectionHead}>
          <h2 id="lang-title" className={styles.h2}>
            {t("LP_LANG_TITLE")}
          </h2>
          <p className={styles.sectionSub}>{t("LP_LANG_SUB")}</p>
        </header>
        {!shown || !byLanguage || !labels ? (
          <p className={styles.notMeasured}>{t("LP_NOT_MEASURED")}</p>
        ) : (
          <>
            <p className={styles.langCaption}>{t("LP_LANG_COL")}</p>
            <ul className={styles.langGrid} lang="en">
              {codes.map((code) => (
                <li key={code} className={styles.langTile}>
                  <h3 className={styles.langName}>{labels.languages?.[code] ?? code}</h3>
                  <Row label={labels.systems.full} m={byLanguage[code]?.full} full />
                  <Row label={labels.systems.bm25} m={byLanguage[code]?.bm25} />
                </li>
              ))}
            </ul>
          </>
        )}
      </div>
    </section>
  );
}

function Row({ label, m, full = false }: { label: string; m: HitMetrics | undefined; full?: boolean }) {
  const { t } = useI18n();
  const p = m?.hit5;
  if (!p || !p.n) {
    return (
      <div className={styles.langRow}>
        <span className={styles.langSystem}>{label}</span>
        <span className={styles.notMeasured}>{t("LP_NOT_MEASURED")}</span>
      </div>
    );
  }
  const width = `${Math.round((100 * p.hits) / p.n)}%`;
  const key: SystemKey = full ? "full" : "bm25";
  return (
    <div className={styles.langRow} data-system={key}>
      <span className={styles.langSystem}>{label}</span>
      <span className={styles.langCount}>
        {p.hits}/{p.n}
      </span>
      <span className={full ? styles.barTrack : styles.barTrackThin} aria-hidden="true">
        <span className={full ? styles.barFull : styles.barBm25} style={{ width }} />
      </span>
    </div>
  );
}
