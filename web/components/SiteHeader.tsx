"use client";

import { usePathname } from "next/navigation";
import { useState } from "react";
import { useI18n } from "@/lib/i18n";
import { type StringKey } from "@/lib/strings";
import { LangToggle } from "./LangToggle";
import { Wordmark } from "./Wordmark";
import styles from "./SiteHeader.module.css";

const PAGES: { href: string; label: StringKey }[] = [
  { href: "/search/", label: "NAV_SEARCH" },
  { href: "/batch/", label: "NAV_BATCH" },
  { href: "/#jobs", label: "NAV_JOBS" },
  { href: "/browse/", label: "NAV_BROWSE" },
];

function isCurrent(pathname: string | null, href: string): boolean {
  if (!pathname) return false;
  const path = pathname.endsWith("/") ? pathname : `${pathname}/`;
  return path === href;
}

/** White sticky header: wordmark, a search box that opens /me/?q=, the page links, a green "Find my code" button
 *  and EN | हिं. Below 1024 px the links and search fold behind a menu button. */
export function SiteHeader() {
  const { t } = useI18n();
  const pathname = usePathname();
  const [open, setOpen] = useState(false);
  return (
    <>
    <header className={styles.header}>
      <div className={`container ${styles.inner}`}>
        <div className={styles.brand}>
          <Wordmark stack />
        </div>
        <button
          type="button"
          className={styles.menuBtn}
          aria-expanded={open}
          aria-controls="site-nav"
          onClick={() => setOpen((v) => !v)}
        >
          <span className={styles.menuBars} aria-hidden="true" />
          {t("HM_MENU")}
        </button>
        <div id="site-nav" className={`${styles.panel} ${open ? styles.panelOpen : ""}`}>
          <form className={styles.search} action="/me/" method="get" role="search">
            <label htmlFor="site-q" className="visually-hidden">
              {t("HDR_SEARCH_PH")}
            </label>
            <svg className={styles.searchIcon} viewBox="0 0 24 24" aria-hidden="true" focusable="false">
              <circle cx="11" cy="11" r="6.5" />
              <path d="M16 16l4.5 4.5" />
            </svg>
            <input
              id="site-q"
              type="text"
              name="q"
              maxLength={500}
              placeholder={t("HDR_SEARCH_PH")}
              spellCheck={false}
              autoCorrect="off"
              autoCapitalize="off"
              autoComplete="off"
              dir="auto"
            />
            <button type="submit" className={styles.searchBtn}>
              {t("HDR_SEARCH_BTN")}
            </button>
          </form>
          <nav className={styles.nav}>
            <ul className={styles.pages}>
              {PAGES.map(({ href, label }) => (
                <li key={href}>
                  <a href={href} aria-current={isCurrent(pathname, href) ? "page" : undefined}>
                    {t(label)}
                  </a>
                </li>
              ))}
            </ul>
          </nav>
          <a
            className={styles.cta}
            href="/me/"
            aria-current={isCurrent(pathname, "/me/") ? "page" : undefined}
          >
            {t("NAV_WORKER")}
          </a>
        </div>
        <div className={styles.lang}>
          <LangToggle />
        </div>
      </div>
    </header>
    <p className={styles.apiNotice} role="note">
      {t("API_NOTICE")}
    </p>
    </>
  );
}
