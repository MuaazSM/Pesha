"use client";

import { README_URL, SOURCE_URL } from "@/lib/links";
import { useI18n } from "@/lib/i18n";
import styles from "./SiteFooter.module.css";

/** Footer. The landing page adds the data source line and the source-code link. */
export function SiteFooter({ full = false }: { full?: boolean }) {
  const { t } = useI18n();
  return (
    <footer className={styles.footer}>
      <div className={`container ${styles.inner}`}>
        <div className={styles.text}>
          {full && <p>{t("LP_SOURCES")}</p>}
          <p className={styles.unofficial}>{t("MSG_UNOFFICIAL")}</p>
        </div>
        <nav className={styles.links}>
          <a href={README_URL} rel="noreferrer">
            {t("LNK_README")}
          </a>
          {full && (
            <a href={SOURCE_URL} rel="noreferrer">
              {t("LNK_SOURCE")}
            </a>
          )}
        </nav>
      </div>
    </footer>
  );
}
