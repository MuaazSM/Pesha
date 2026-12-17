"use client";

import { useEffect, useState } from "react";
import { useI18n } from "@/lib/i18n";
import { NCS_JOBS_URL } from "@/lib/links";
import styles from "./Jobs.module.css";

/** One job post as the National Career Service portal showed it (pipeline/build_jobs.py). Never edited. */
interface JobPost {
  title: string;
  employer: string;
  location: string;
  experience: string;
  url: string;
}

interface JobsFile {
  source: string;
  seen_on: string;
  families: Record<string, JobPost[]>;
}

let cache: Promise<JobsFile | null> | null = null;

/** /jobs.json, fetched once per page from this site's own origin. */
function loadJobs(): Promise<JobsFile | null> {
  cache ??= fetch("/jobs.json")
    .then((reply) => (reply.ok ? (reply.json() as Promise<JobsFile>) : null))
    .catch(() => null);
  return cache;
}

/** Real job posts for one NCO family, read from the NCS portal on `seen_on`. Shows nothing when there are none. */
export function Jobs({ familyCode, limit = 3 }: { familyCode: string; limit?: number }) {
  const { t } = useI18n();
  const [data, setData] = useState<JobsFile | null>(null);

  useEffect(() => {
    let current = true;
    loadJobs().then((value) => {
      if (current) setData(value);
    });
    return () => {
      current = false;
    };
  }, []);

  const posts = data?.families[familyCode]?.slice(0, limit) ?? [];
  if (!data || posts.length === 0) return null;
  return (
    <section className={styles.jobs} aria-labelledby={`jobs-${familyCode}`}>
      <h3 id={`jobs-${familyCode}`} className={styles.head}>
        {t("JOBS_HEAD")}
      </h3>
      <p className={styles.note}>
        {t("JOBS_NOTE")} {t("JOBS_SEEN")} <span lang="en">{data.seen_on}</span>.
      </p>
      <ul className={styles.list}>
        {posts.map((post) => (
          <li key={post.url} className={styles.post}>
            <a href={post.url} target="_blank" rel="noreferrer" className={styles.title} lang="en">
              {post.title}
            </a>
            <span className={styles.meta} lang="en">
              {[post.employer, post.location, post.experience].filter(Boolean).join(" · ")}
            </span>
          </li>
        ))}
      </ul>
      <a href={NCS_JOBS_URL} target="_blank" rel="noreferrer" className={styles.all}>
        {t("JOBS_ALL")} ↗
      </a>
    </section>
  );
}
