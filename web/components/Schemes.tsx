"use client";

import { useEffect, useState } from "react";
import { useI18n } from "@/lib/i18n";
import styles from "./Jobs.module.css";

/** pipeline/build_schemes.py: official scheme names, links and "who it is for", copied from each official page. */
interface SchemesFile {
  seen_on: string;
  schemes: Record<string, { name: string; url: string; for_whom: string }>;
  families: Record<string, { scheme: string; trade: string }[]>;
}

let cache: Promise<SchemesFile | null> | null = null;

function loadSchemes(): Promise<SchemesFile | null> {
  cache ??= fetch("/schemes.json")
    .then((reply) => (reply.ok ? (reply.json() as Promise<SchemesFile>) : null))
    .catch(() => null);
  return cache;
}

/** Government schemes whose official page names this family's kind of work. Shows nothing when there are none. */
export function Schemes({ familyCode }: { familyCode: string }) {
  const { t } = useI18n();
  const [data, setData] = useState<SchemesFile | null>(null);

  useEffect(() => {
    let current = true;
    loadSchemes().then((value) => {
      if (current) setData(value);
    });
    return () => {
      current = false;
    };
  }, []);

  const entries = data?.families[familyCode] ?? [];
  if (!data || entries.length === 0) return null;
  return (
    <section className={styles.jobs} aria-labelledby={`schemes-${familyCode}`}>
      <h3 id={`schemes-${familyCode}`} className={styles.head}>
        {t("SCHEMES_HEAD")}
      </h3>
      <p className={styles.note}>{t("SCHEMES_NOTE")}</p>
      <ul className={styles.list}>
        {entries.map(({ scheme, trade }) => {
          const info = data.schemes[scheme];
          if (!info) return null;
          return (
            <li key={`${scheme}-${trade}`} className={styles.post}>
              <a href={info.url} target="_blank" rel="noreferrer" className={styles.title} lang="en">
                {info.name}
              </a>
              <span className={styles.meta}>
                {t("SCHEMES_NAMES")}: <span lang="en">{trade}</span>
              </span>
              {info.for_whom && (
                <span className={styles.meta} lang="en">
                  “{info.for_whom}”
                </span>
              )}
            </li>
          );
        })}
      </ul>
    </section>
  );
}
