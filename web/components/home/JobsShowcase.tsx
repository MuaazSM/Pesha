"use client";

import { useEffect, useState } from "react";
import { useI18n } from "@/lib/i18n";
import styles from "./JobsShowcase.module.css";

// Real job posts from /jobs.json (read from the National Career Service portal), one per kind of work, shown on the
// landing page. Family titles are NCO-2015 official text, as published; posts are shown as NCS lists them.

interface JobPost {
  title: string;
  employer: string;
  location: string;
  experience: string;
  url: string;
}

interface JobsFile {
  seen_on: string;
  families: Record<string, JobPost[]>;
}

const SHOWN: Array<[string, string]> = [
  ["5414", "Security Guards"],
  ["7411", "Building and Related Electricians"],
  ["9621", "Messengers, Package Deliverers and Luggage Porters"],
  ["7212", "Welders and Flame Cutters"],
  ["8153", "Sewing Machine Operators"],
  ["9111", "Domestic Cleaners and Helpers"],
];

export function JobsShowcase() {
  const { t } = useI18n();
  const [data, setData] = useState<JobsFile | null>(null);

  useEffect(() => {
    let live = true;
    fetch("/jobs.json")
      .then((reply) => (reply.ok ? (reply.json() as Promise<JobsFile>) : null))
      .then((value) => live && setData(value))
      .catch(() => {});
    return () => {
      live = false;
    };
  }, []);

  const cards = data
    ? SHOWN.flatMap(([code, family]) => {
        const post = data.families[code]?.[0];
        return post ? [{ code, family, post }] : [];
      })
    : [];
  const kinds = data ? Object.keys(data.families).length : null;

  return (
    <section id="jobs" className={styles.section}>
      <div className={styles.wrap}>
        <header className={styles.head}>
          <p className={styles.kick}>{t("HM_JOBS_KICK")}</p>
          <h2 className={styles.title}>
            {t("HM_JOBS_TITLE_A")} <span className={styles.green}>{t("HM_JOBS_TITLE_B")}</span>
          </h2>
          <p className={styles.sub}>{t("HM_JOBS_SUB")}</p>
        </header>

        {cards.length > 0 && (
          <ul className={styles.grid}>
            {cards.map(({ code, family, post }) => (
              <li key={post.url} className={styles.card}>
                <span className={styles.family} lang="en">
                  <b>{code}</b> {family}
                </span>
                <a href={post.url} target="_blank" rel="noreferrer" className={styles.job} lang="en">
                  {post.title}
                </a>
                <span className={styles.meta} lang="en">
                  {[post.employer, post.location, post.experience].filter(Boolean).join(" · ")}
                </span>
                <span className={styles.open}>{t("JOBS_OPEN")} ↗</span>
              </li>
            ))}
          </ul>
        )}

        <div className={styles.foot}>
          <a className={styles.cta} href="/me/">
            {t("HM_JOBS_CTA")} <span aria-hidden="true">→</span>
          </a>
          {data && kinds !== null && (
            <p className={styles.note}>
              {t("HM_JOBS_COUNT_A")} <span lang="en">{kinds}</span> {t("HM_JOBS_COUNT_B")} {t("JOBS_SEEN")}{" "}
              <span lang="en">{data.seen_on}</span>. {t("HM_JOBS_PAY")}
            </p>
          )}
        </div>
      </div>
    </section>
  );
}
