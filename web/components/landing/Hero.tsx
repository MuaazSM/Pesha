"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { LANDING_CHIPS } from "@/lib/examples";
import { searchHref } from "@/lib/links";
import { textLang, useI18n } from "@/lib/i18n";
import type { SearchResponse } from "@/lib/types";
import { Chips } from "../Chips";
import { FamilyCode, OccupationCode } from "../Code";
import { SearchIcon } from "../Icons";
import { useExampleSearch } from "./LiveCompare";
import styles from "./Landing.module.css";

const MAX_CHARS = 500;
const PREVIEW_FAMILIES = 2;
const PREVIEW_OCCUPATIONS = 2;

export function Hero() {
  const { t } = useI18n();
  const router = useRouter();
  const [text, setText] = useState("");
  const example = useExampleSearch();

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    router.push(searchHref(text));
  }

  return (
    <section className={styles.hero}>
      <div className="container">
        <div className={styles.heroGrid}>
          <div className={styles.heroMain}>
            <p className={styles.eyebrow}>{t("LP_EYEBROW")}</p>
            <h1 id="hero-title" className={styles.display}>
              {t("LP_TITLE")}
            </h1>
            <p className={styles.lede}>{t("LP_SUB")}</p>
            <form className={styles.heroForm} onSubmit={onSubmit} role="search">
              <label htmlFor="hero-q" className={styles.searchLabel}>
                {t("TAGLINE")}
              </label>
              <div className={styles.searchBox}>
                <span className={styles.searchIcon}>
                  <SearchIcon />
                </span>
                <input
                  id="hero-q"
                  type="text"
                  className={styles.heroInput}
                  name="q"
                  maxLength={MAX_CHARS}
                  placeholder={t("PLACEHOLDER")}
                  value={text}
                  lang={textLang(text)}
                  dir="auto"
                  onChange={(e) => setText(e.target.value)}
                  spellCheck={false}
                  autoCorrect="off"
                  autoCapitalize="off"
                  autoComplete="off"
                />
                <button type="submit" className={styles.primary}>
                  {t("BTN_SEARCH")}
                </button>
              </div>
              <p className={styles.privacy}>
                <InfoIcon />
                {t("PRIVACY")}
              </p>
            </form>
            <div className={styles.heroChips}>
              <Chips queries={LANDING_CHIPS} />
            </div>
            <p className={styles.workerLink}>
              <Link href="/me/">{t("LP_WORKER_LINK")} →</Link>
            </p>
          </div>
          {example !== null && example !== "failed" && <Preview response={example} />}
        </div>
      </div>
    </section>
  );
}

/** Right-hand preview: the live answer for the example query (top families and their first occupations).
 *  Shown only when that search answered confidently; there is no static stand-in. */
function Preview({ response }: { response: SearchResponse }) {
  const families = response.results.slice(0, PREVIEW_FAMILIES);
  if (response.state !== "ok" || families.length === 0) return null;
  const query = response.query.raw;
  return (
    <aside className={styles.preview}>
      <Link className={styles.previewQuery} href={searchHref(query)} lang={textLang(query)} dir="auto">
        {query}
      </Link>
      {families.map((family, i) => (
        <div key={family.family_code} className={styles.previewFamily}>
          <FamilyCode code={family.family_code} />
          <span className={styles.previewTitle} lang="en">
            {family.family_title}
          </span>
          {i === 0 && family.occupations.length > 0 && (
            <ul className={styles.previewOccupations}>
              {family.occupations.slice(0, PREVIEW_OCCUPATIONS).map((occ) => (
                <li key={occ.code}>
                  <OccupationCode code={occ.code} />
                  <span className={styles.previewOccTitle} lang="en">
                    {occ.title}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </div>
      ))}
    </aside>
  );
}

function InfoIcon() {
  return (
    <svg className={styles.icon} viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <circle cx="12" cy="12" r="8.5" />
      <path d="M12 11v5.5M12 7.8v.2" />
    </svg>
  );
}
