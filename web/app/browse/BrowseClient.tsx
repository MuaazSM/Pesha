"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { FamilyCode } from "@/components/Code";
import { OccupationRow } from "@/components/OccupationRow";
import { useI18n } from "@/lib/i18n";
import { fetchBrowse, type BrowseResponse } from "./browse";
import styles from "./browse.module.css";

function hrefFor(division: string | null, family: string | null): string {
  const params = new URLSearchParams();
  if (division) params.set("division", division);
  if (family) params.set("family", family);
  const query = params.toString();
  return `/browse/${query ? `?${query}` : ""}`;
}

/** Division > Family > Occupation, one level per page; the address holds the position. */
export function BrowseClient({ division, family }: { division: string | null; family: string | null }) {
  const { t } = useI18n();
  const [data, setData] = useState<BrowseResponse | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    setData(null);
    fetchBrowse(division, family, controller.signal)
      .then(setData)
      .catch(() => {});
    return () => controller.abort();
  }, [division, family]);

  const trail = data?.trail ?? [];
  const divisionStep = trail[0];
  const familyStep = trail[1];

  return (
    <main className={`container ${styles.main}`}>
      <h1 className={styles.heading}>{t("BTN_BROWSE")}</h1>
      <nav aria-label={t("BTN_BROWSE")} className={styles.crumbs}>
        <ol>
          <li>
            {divisionStep ? <Link href={hrefFor(null, null)}>{t("BROWSE_ROOT")}</Link> : <span aria-current="page">{t("BROWSE_ROOT")}</span>}
          </li>
          {divisionStep && (
            <li>
              {familyStep ? (
                <Link href={hrefFor(divisionStep.code, null)} lang="en">{divisionStep.title}</Link>
              ) : (
                <span aria-current="page" lang="en">{divisionStep.title}</span>
              )}
            </li>
          )}
          {familyStep && (
            <li>
              <span aria-current="page" lang="en">{familyStep.title}</span>
            </li>
          )}
        </ol>
      </nav>
      {data && data.level !== "occupation" && (
        <ul className={styles.list}>
          {data.items.map((item) => (
            <li key={item.code} className={styles.item}>
              <Link
                href={data.level === "division" ? hrefFor(item.code, null) : hrefFor(divisionStep?.code ?? null, item.code)}
                className={styles.link}
              >
                {data.level === "family" ? <FamilyCode code={item.code} /> : <span className={styles.division}>{item.code}</span>}
                <span className={styles.title} lang="en">{item.title}</span>
              </Link>
            </li>
          ))}
        </ul>
      )}
      {data && data.level === "occupation" && (
        <ul className={styles.list}>
          {data.items.map((item) => (
            <OccupationRow
              key={item.code}
              hit={{ code: item.code, title: item.title, dense: null, has_description: item.has_description ?? false }}
            />
          ))}
        </ul>
      )}
    </main>
  );
}
