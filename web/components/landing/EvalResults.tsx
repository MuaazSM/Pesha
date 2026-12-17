"use client";

import { useEffect, useState } from "react";
import { evalReport } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import type { EvalLabels, EvalReport, HitMetrics, Proportion, SystemKey } from "@/lib/types";
import styles from "./Landing.module.css";

const SYSTEMS: SystemKey[] = ["bm25", "dense", "full"];

/** E3 from reports/eval.json: two headline figures for what ships (Full), one line for keyword search, and
 *  under "See all numbers" Hit@1 and Hit@5 per system from reports/eval.json. The row and column labels are the report's own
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
    <section className={`${styles.section} ${styles.ruled}`} aria-labelledby="results-title">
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
          <>
            {systems?.full && measured(systems.full.hit5) && measured(systems.full.hit1) && (
              <div className={styles.stats}>
                <p className={styles.stat}>
                  <span className={styles.statNum}>{whole(systems.full.hit5.rate)}%</span>
                  <span className={styles.statLabel}>{t("LP_STAT_TOP5")}</span>
                </p>
                <p className={styles.stat}>
                  <span className={styles.statNum}>{whole(systems.full.hit1.rate)}%</span>
                  <span className={styles.statLabel}>{t("LP_STAT_TOP1")}</span>
                </p>
                <p className={styles.statFoot}>
                  {measured(systems.bm25?.hit5) && (
                    <>
                      {t("LP_STAT_BASE")} <span lang="en">{whole(systems.bm25.hit5.rate)}%</span>.{" "}
                    </>
                  )}
                  {t("LP_STAT_N")} <span lang="en">{systems.full.hit1.n}</span>.
                </p>
              </div>
            )}
            <details className={styles.more}>
              <summary>{t("LP_RESULTS_MORE")}</summary>
            <div className={styles.tableWrap}>
              <table className={styles.table} lang="en">
                <thead>
                  <tr>
                    <td />
                    <th scope="col">{labels.hit1}</th>
                    <th scope="col">{labels.ci}</th>
                    <th scope="col">{labels.hit5}</th>
                    <th scope="col">{labels.ci}</th>
                  </tr>
                </thead>
                <tbody>
                  {SYSTEMS.map((key) => {
                    const metrics: HitMetrics | undefined = systems?.[key];
                    return (
                      <tr key={key} className={key === "full" ? styles.fullRow : undefined}>
                        <th scope="row">{labels.systems[key]}</th>
                        <td>
                          <Rate p={metrics?.hit1} />
                        </td>
                        <td>
                          <Interval p={metrics?.hit1} />
                        </td>
                        <td>
                          <Rate p={metrics?.hit5} />
                        </td>
                        <td>
                          <Interval p={metrics?.hit5} />
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
            <ul className={styles.metricCards} lang="en">
              {SYSTEMS.map((key) => (
                <MetricCard key={key} name={labels.systems[key]} metrics={systems?.[key]} labels={labels}
                  best={key === "full"} />
              ))}
            </ul>
            </details>
          </>
        )}
      </div>
    </section>
  );
}

/** A rate as a whole percent, for the headline figures; the exact figures are in "See all numbers". */
function whole(x: number): string {
  return Math.round(100 * x).toString();
}

function pct(x: number): string {
  return (100 * x).toFixed(1);
}

function measured(p: Proportion | undefined): p is Proportion {
  return Boolean(p && p.n);
}

function NotMeasured() {
  const { t } = useI18n();
  return <span className={styles.notMeasured}>{t("LP_NOT_MEASURED")}</span>;
}

/** The rate, then hits/n under it. */
function Rate({ p }: { p: Proportion | undefined }) {
  if (!measured(p)) return <NotMeasured />;
  return (
    <span className={styles.metric}>
      <span className={styles.rate}>{pct(p.rate)}%</span>
      <span className={styles.detail}>
        {p.hits}/{p.n}
      </span>
    </span>
  );
}

/** The Wilson interval, as in the report. */
function Interval({ p }: { p: Proportion | undefined }) {
  if (!measured(p)) return <NotMeasured />;
  return (
    <span className={styles.detail}>
      {pct(p.wilson[0])}–{pct(p.wilson[1])}
    </span>
  );
}

/** Below 720 px: one card per system, the same numbers as the table. */
function MetricCard({ name, metrics, labels, best }: {
  name: string;
  metrics: HitMetrics | undefined;
  labels: EvalLabels;
  best: boolean;
}) {
  return (
    <li className={`${styles.metricCard} ${best ? styles.metricCardBest : ""}`}>
      <p className={styles.metricName}>{name}</p>
      <dl className={styles.metricList}>
        <dt>{labels.hit1}</dt>
        <dd>
          <Rate p={metrics?.hit1} />
        </dd>
        <dt className={styles.metricSub}>{labels.ci}</dt>
        <dd>
          <Interval p={metrics?.hit1} />
        </dd>
        <dt>{labels.hit5}</dt>
        <dd>
          <Rate p={metrics?.hit5} />
        </dd>
        <dt className={styles.metricSub}>{labels.ci}</dt>
        <dd>
          <Interval p={metrics?.hit5} />
        </dd>
      </dl>
    </li>
  );
}
