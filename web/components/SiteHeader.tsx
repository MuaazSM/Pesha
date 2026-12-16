"use client";

import { README_URL } from "@/lib/links";
import { useI18n } from "@/lib/i18n";
import { LangToggle } from "./LangToggle";
import { Wordmark } from "./Wordmark";
import styles from "./SiteHeader.module.css";

export function SiteHeader() {
  const { t } = useI18n();
  return (
    <header className={styles.header}>
      <div className={`container ${styles.inner}`}>
        <Wordmark />
        <nav className={styles.nav}>
          <a href={README_URL} rel="noreferrer">
            {t("LNK_README")}
          </a>
          <LangToggle />
        </nav>
      </div>
    </header>
  );
}
