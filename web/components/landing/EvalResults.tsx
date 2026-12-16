"use client";

import { useEffect, useState } from "react";
import { evalReport } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import type { EvalLabels, EvalReport, HitMetrics, Proportion, SystemKey } from "@/lib/types";
import styles from "./Landing.module.css";

const SYSTEMS: SystemKey[] = ["bm25", "dense", "full"];

/** E3 Hit@1 and Hit@5 per system from reports/eval.json. The row and column labels are the report's own
 *  (eval.json "labels", the same words as reports/eval.md); without a report only "not measured" shows. */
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
  const labels = report?.labels ?? null;

  return (
    <section className={styles.section} aria-labelledby="results-title">
      <div className="container">
        <header className={styles.sectionHead}>
          <h2 id="results-title" className={styles.h2}>
            {t("LP_RESULTS_TITLE")}
          </h2>
          <p className={styles.sectionSub}>{t(systems ? "LP_RESULTS_SUB" : "LP_RESULTS_PENDING")}</p>
        </header>
        {labels === null ? (
          <p className={styles.notMeasured}>{t("LP_NOT_MEASURED")}</p>
        ) : (
        <div className={styles.tableWrap}>
          <table className={styles.table} lang="en">
            <thead>
              <tr>
                <td />
                <th scope="col">{labels.hit1}</th>
                <th scope="col">{labels.hit5}</th>
              </tr>
            </thead>
            <tbody>
              {SYSTEMS.map((key) => {
                const metrics: HitMetrics | undefined = systems?.[key];
                return (
                  <tr key={key} className={key === "full" ? styles.fullRow : undefined}>
                    <th scope="row">{labels.systems[key]}</th>
                    <td>
                      <Cell p={metrics?.hit1} labels={labels} />
                    </td>
                    <td>
                      <Cell p={metrics?.hit5} labels={labels} />
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
        )}
      </div>
    </section>
  );
}

function pct(x: number): string {
  return (100 * x).toFixed(1);
}

function Cell({ p, labels }: { p: Proportion | undefined; labels: EvalLabels }) {
  const { t } = useI18n();
  if (!p || !p.n) return <span className={styles.notMeasured}>{t("LP_NOT_MEASURED")}</span>;
  return (
    <span className={styles.metric}>
      <span className={styles.rate}>{pct(p.rate)}%</span>
      <span className={styles.detail}>
        {p.hits}/{p.n} · {labels.ci} {pct(p.wilson[0])}–{pct(p.wilson[1])}
      </span>
    </span>
  );
}
