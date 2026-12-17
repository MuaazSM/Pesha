"use client";

import { APPRENTICESHIP_URL, README_URL, SOURCE_URL } from "@/lib/links";
import { useI18n } from "@/lib/i18n";
import type { StringKey } from "@/lib/strings";
import { Wordmark } from "./Wordmark";
import styles from "./SiteFooter.module.css";

const QUICK: { href: string; label: StringKey }[] = [
  { href: "/me/", label: "NAV_WORKER" },
  { href: "/search/", label: "NAV_SEARCH" },
  { href: "/batch/", label: "NAV_BATCH" },
  { href: "/browse/", label: "NAV_BROWSE" },
];

// Official sites the app already points workers to.
const USEFUL: { href: string; label: StringKey }[] = [
  { href: "https://eshram.gov.in", label: "FT_ESHRAM" },
  { href: "https://www.ncs.gov.in", label: "FT_NCS" },
  { href: APPRENTICESHIP_URL, label: "FT_APPR" },
];

const MORE: { href: string; label: StringKey }[] = [
  { href: README_URL, label: "LNK_README" },
  { href: SOURCE_URL, label: "LNK_SOURCE" },
];

/** Deep slate footer with a slanted top: brand, data source and the unofficial notice; then three link columns. */
export function SiteFooter({ full = false }: { full?: boolean }) {
  const { t } = useI18n();
  return (
    <footer className={`${styles.footer} ${full ? styles.flush : ""}`}>
      <div className={`container ${styles.inner}`}>
        <div className={styles.about}>
          <div className={styles.brand}>
            <Wordmark descriptor={false} size="sm" />
          </div>
          <p className={styles.sources}>{t("LP_SOURCES")}</p>
          <p className={styles.unofficial}>{t("MSG_UNOFFICIAL")}</p>
        </div>
        <Column title="FT_QUICK" links={QUICK} external={false} />
        <Column title="FT_USEFUL" links={USEFUL} external />
        <Column title="FT_MORE" links={MORE} external />
      </div>
      <div className={styles.bottom}>
        <div className={`container ${styles.bottomInner}`}>
          <span>{t("LP_EYEBROW")}</span>
        </div>
      </div>
    </footer>
  );
}

function Column({ title, links, external }: { title: StringKey; links: { href: string; label: StringKey }[]; external: boolean }) {
  const { t } = useI18n();
  return (
    <div className={styles.col}>
      <h2 className={styles.colTitle}>{t(title)}</h2>
      <ul className={styles.links}>
        {links.map((l) => (
          <li key={l.href}>
            <a href={l.href} rel={external ? "noreferrer" : undefined}>
              <svg viewBox="0 0 16 16" aria-hidden="true" focusable="false">
                <path d="M6 4l4 4-4 4" />
              </svg>
              {t(l.label)}
            </a>
          </li>
        ))}
      </ul>
    </div>
  );
}
