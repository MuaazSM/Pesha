"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { health, search } from "@/lib/api";
import { searchHref } from "@/lib/links";
import { textLang, useI18n } from "@/lib/i18n";
import { isStringKey } from "@/lib/strings";
import type { SearchResponse } from "@/lib/types";
import { CompareColumns } from "../CompareColumns";
import { ArrowIcon, SearchIcon } from "../Icons";
import { Notice } from "../Notice";
import { SourceLine } from "../SourceLine";
import styles from "./Landing.module.css";

// One live search per page view for the configured example query, shared by the hero preview and this section.
let pending: Promise<SearchResponse> | null = null;

function exampleSearch(): Promise<SearchResponse> {
  if (pending === null) {
    pending = health().then((h) => search({ q: h.example_query, compare: true }));
    pending.catch(() => {
      pending = null;
    });
  }
  return pending;
}

/** The live /api/search answer for the configured example query: null while loading, "failed" on error. */
export function useExampleSearch(): SearchResponse | null | "failed" {
  const [state, setState] = useState<SearchResponse | null | "failed">(null);
  useEffect(() => {
    let live = true;
    exampleSearch()
      .then((r) => live && setState(r))
      .catch(() => live && setState("failed"));
    return () => {
      live = false;
    };
  }, []);
  return state;
}

/** Real output: keyword search's top five beside ours, for the configured example query. */
export function LiveCompare() {
  const { t } = useI18n();
  const state = useExampleSearch();
  const response = state === "failed" ? null : state;
  const failed = state === "failed";

  const query = response?.query.raw ?? "";
  const notice = response && isStringKey(response.notice) ? response.notice : null;

  return (
    <section className={`${styles.section} ${styles.band}`} aria-labelledby="compare-title">
      <div className="container">
        <header className={styles.sectionHead}>
          <h2 id="compare-title" className={styles.h2}>
            {t("LP_COMPARE_TITLE")}
          </h2>
          <p className={styles.sectionSub}>{t("LP_COMPARE_SUB")}</p>
        </header>
        <div className={styles.compareBody} aria-busy={!response && !failed}>
          {response && (
            <>
              <p className={styles.queryBox}>
                <SearchIcon className={styles.queryIcon} />
                <span className={styles.queryText} lang={textLang(query)} dir="auto">
                  {query}
                </span>
              </p>
              {notice && <Notice message={notice} />}
              {response.results.length > 0 && (
                <CompareColumns
                  keyword={response.keyword_results ?? []}
                  meaning={response.results}
                  compact
                  headingLevel="h3"
                />
              )}
              <SourceLine source={response.embed_source} />
              <Link className={styles.secondary} href={searchHref(query, true)}>
                <span>{t("LP_CTA")}</span>
                <ArrowIcon />
              </Link>
            </>
          )}
          {!response && !failed && <div className={styles.placeholder} aria-hidden="true" />}
        </div>
      </div>
    </section>
  );
}
