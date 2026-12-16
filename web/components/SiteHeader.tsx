import { README_URL } from "@/lib/links";
import { t } from "@/lib/strings";
import { Wordmark } from "./Wordmark";
import styles from "./SiteHeader.module.css";

export function SiteHeader() {
  return (
    <header className={styles.header}>
      <div className={`container ${styles.inner}`}>
        <Wordmark />
        <nav className={styles.nav}>
          <a href={README_URL} rel="noreferrer">
            {t("LNK_README")}
          </a>
        </nav>
      </div>
    </header>
  );
}
