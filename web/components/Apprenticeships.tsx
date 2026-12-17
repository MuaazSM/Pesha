"use client";

import { useEffect, useState } from "react";
import { useI18n } from "@/lib/i18n";
import { APPRENTICESHIP_URL } from "@/lib/links";
import styles from "./Jobs.module.css";

/** One opening as the Apprenticeship portal listed it (pipeline/build_apprenticeships.py). Never edited. */
interface Opening {
  title: string;
  employer: string;
  location: string;
  stipend: string;
  posted: string;
  url: string;
}

interface OpeningsFile {
  seen_on: string;
  families: Record<string, Opening[]>;
}

let cache: Promise<OpeningsFile | null> | null = null;

function loadOpenings(): Promise<OpeningsFile | null> {
  cache ??= fetch("/apprenticeships.json")
    .then((reply) => (reply.ok ? (reply.json() as Promise<OpeningsFile>) : null))
    .catch(() => null);
  return cache;
}

/** Paid apprenticeship openings for one NCO family, from the government's Apprenticeship portal. */
export function Apprenticeships({ familyCode, limit = 3 }: { familyCode: string; limit?: number }) {
  const { t } = useI18n();
  const [data, setData] = useState<OpeningsFile | null>(null);

  useEffect(() => {
    let current = true;
    loadOpenings().then((value) => {
      if (current) setData(value);
    });
    return () => {
      current = false;
    };
  }, []);

  const openings = data?.families[familyCode]?.slice(0, limit) ?? [];
  if (!data || openings.length === 0) return null;
  return (
    <section className={styles.jobs} aria-labelledby={`appr-${familyCode}`}>
      <h3 id={`appr-${familyCode}`} className={styles.head}>
        {t("APPR_HEAD")}
      </h3>
      <p className={styles.note}>
        {t("APPR_NOTE")} {t("JOBS_SEEN")} <span lang="en">{data.seen_on}</span>.
      </p>
      <ul className={styles.list}>
        {openings.map((opening) => (
          <li key={opening.url} className={styles.post}>
            <a href={opening.url} target="_blank" rel="noreferrer" className={styles.title} lang="en">
              {opening.title}
            </a>
            <span className={styles.meta} lang="en">
              {[opening.employer, opening.location].filter(Boolean).join(" · ")}
            </span>
            {opening.stipend && (
              <span className={styles.meta}>
                {t("APPR_STIPEND")}
                <span lang="en">{opening.stipend}</span>
              </span>
            )}
          </li>
        ))}
      </ul>
      <a href={APPRENTICESHIP_URL} target="_blank" rel="noreferrer" className={styles.all}>
        {t("APPR_ALL")} ↗
      </a>
    </section>
  );
}
