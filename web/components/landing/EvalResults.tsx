"use client";

import { useEffect, useState } from "react";
import { evalReport } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import { type StringKey } from "@/lib/strings";
import type { EvalReport, HitMetrics, Proportion, SystemKey } from "@/lib/types";
import styles from "./Landing.module.css";

const SYSTEMS: [SystemKey, StringKey][] = [
  ["bm25", "EV_SYS_BM25"],
  ["dense", "EV_SYS_DENSE"],
  ["full", "EV_SYS_FULL"],
];

/** E3 Hit@1 and Hit@5 per system from reports/eval.json; anything missing reads "not measured". */
export function EvalResults() {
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

  const e3 = report?.sets?.e3;
  const systems = e3 && e3.status === "run" ? e3.systems : null;

  return (
    <section className={styles.section} aria-labelledby="results-title">
      <div className="container">
        <header className={styles.sectionHead}>
          <h2 id="results-title" className={styles.h2}>
            {t("LP_RESULTS_TITLE")}
          </h2>
          <p className={styles.sectionSub}>{t("LP_RESULTS_SUB")}</p>
        </header>
        <div className={styles.tableWrap}>
          <table className={styles.table}>
            <thead>
              <tr>
                <td />
                <th scope="col">{t("EV_HIT1")}</th>
                <th scope="col">{t("EV_HIT5")}</th>
              </tr>
            </thead>
            <tbody>
              {SYSTEMS.map(([key, label]) => {
                const metrics: HitMetrics | undefined = systems?.[key];
                return (
                  <tr key={key} className={key === "full" ? styles.fullRow : undefined}>
                    <th scope="row">{t(label)}</th>
                    <td>
                      <Cell p={metrics?.hit1} />
                    </td>
                    <td>
                      <Cell p={metrics?.hit5} />
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </section>
  );
}

function pct(x: number): string {
  return (100 * x).toFixed(1);
}

function Cell({ p }: { p: Proportion | undefined }) {
  const { t } = useI18n();
  if (!p || !p.n) return <span className={styles.notMeasured}>{t("LP_NOT_MEASURED")}</span>;
  return (
    <span className={styles.metric}>
      <span className={styles.rate}>{pct(p.rate)}%</span>
      <span className={styles.detail}>
        {p.hits}/{p.n} · {t("EV_CI")} {pct(p.wilson[0])}–{pct(p.wilson[1])}
      </span>
    </span>
  );
}
