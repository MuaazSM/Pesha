import { t } from "@/lib/strings";
import styles from "./Landing.module.css";


export function OneModel() {
  return (
    <section className={styles.section} aria-labelledby="onemodel-title">
      <div className="container">
        <div className={styles.oneModel}>
          <header className={styles.oneModelText}>
            <h2 id="onemodel-title" className={styles.h2}>
              {t("LP_ONEMODEL_TITLE")}
            </h2>
            <p className={styles.sectionSub}>{t("LP_ONEMODEL_BODY")}</p>
          </header>
        </div>
      </div>
    </section>
  );
}
