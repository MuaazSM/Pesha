import { README_URL, SOURCE_URL } from "@/lib/links";
import { t } from "@/lib/strings";
import styles from "./SiteFooter.module.css";

/** Footer. The landing page adds the data source line and the source-code link. */
export function SiteFooter({ full = false }: { full?: boolean }) {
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
