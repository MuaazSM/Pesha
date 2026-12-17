"use client";

import { README_URL, SOURCE_URL } from "@/lib/links";
import { useI18n } from "@/lib/i18n";
import { Wordmark } from "./Wordmark";
import styles from "./SiteFooter.module.css";

/** Footer: wordmark and data source on the left, the unofficial notice and links on the right.
 *  The landing page (`full`) adds the data source line and the source-code link. */
export function SiteFooter({ full = false }: { full?: boolean }) {
  const { t } = useI18n();
  return (
    <footer className={`${styles.footer} ${full ? styles.flush : ""}`}>
      <div className={`container ${styles.inner}`}>
        <div className={styles.about}>
          <Wordmark descriptor={false} size="sm" />
          {full && <p className={styles.sources}>{t("LP_SOURCES")}</p>}
        </div>
        <div className={styles.side}>
          <p className={styles.unofficial}>{t("MSG_UNOFFICIAL")}</p>
          <ul className={styles.links}>
            <li>
              <a href={README_URL} rel="noreferrer">
                {t("LNK_README")}
              </a>
            </li>
            {full && (
              <li>
                <a href={SOURCE_URL} rel="noreferrer">
                  {t("LNK_SOURCE")}
                </a>
              </li>
            )}
          </ul>
        </div>
      </div>
    </footer>
  );
}
