"use client";

import { usePathname } from "next/navigation";
import { README_URL } from "@/lib/links";
import { useI18n } from "@/lib/i18n";
import { type StringKey } from "@/lib/strings";
import { LangToggle } from "./LangToggle";
import { Wordmark } from "./Wordmark";
import styles from "./SiteHeader.module.css";

const PAGES: { href: string; label: StringKey }[] = [
  { href: "/me/", label: "NAV_WORKER" },
  { href: "/search/", label: "NAV_SEARCH" },
  { href: "/batch/", label: "NAV_BATCH" },
  { href: "/browse/", label: "NAV_BROWSE" },
];

function isCurrent(pathname: string | null, href: string): boolean {
  if (!pathname) return false;
  const path = pathname.endsWith("/") ? pathname : `${pathname}/`;
  return path === href;
}

/** Wordmark, the four links, and EN | हिं. Below 768 px the links become a 2 × 2 grid under the wordmark. */
export function SiteHeader() {
  const { t } = useI18n();
  const pathname = usePathname();
  return (
    <header className={styles.header}>
      <div className={`container ${styles.inner}`}>
        <div className={styles.brand}>
          <Wordmark />
        </div>
        <nav className={styles.nav}>
          <ul className={styles.pages}>
            {PAGES.map(({ href, label }) => (
              <li key={href}>
                <a href={href} aria-current={isCurrent(pathname, href) ? "page" : undefined}>
                  {t(label)}
                </a>
              </li>
            ))}
            <li>
              <a href={README_URL} rel="noreferrer">
                {t("LNK_README")}
              </a>
            </li>
          </ul>
        </nav>
        <div className={styles.lang}>
          <LangToggle />
        </div>
      </div>
    </header>
  );
}
