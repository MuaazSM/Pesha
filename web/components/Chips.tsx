import Link from "next/link";
import { searchHref } from "@/lib/links";
import { langOf } from "@/lib/script";
import styles from "./Chips.module.css";

interface Props {
  queries: string[];
  onPick?: (query: string) => void;
  /** Optional accessible name for the list. */
  label?: string;
}

/** `lang` for an example query: its Indian script by Unicode range, otherwise English. */
function chipLang(query: string): string {
  return langOf(query) ?? "en";
}

/** Example queries, each in its own script. As links they open the app; with onPick they fill and run the search
 *  in place. Urdu chips run right to left. */
export function Chips({ queries, onPick, label }: Props) {
  return (
    <ul className={styles.chips} aria-label={label}>
      {queries.map((query) => {
        const lang = chipLang(query);
        const className = lang === "ur" ? `${styles.chip} ${styles.urdu}` : styles.chip;
        const dir = lang === "ur" ? "rtl" : undefined;
        return (
          <li key={query} className={styles.item}>
            {onPick ? (
              <button type="button" className={className} lang={lang} dir={dir} onClick={() => onPick(query)}>
                {query}
              </button>
            ) : (
              <Link className={className} lang={lang} dir={dir} href={searchHref(query)}>
                {query}
              </Link>
            )}
          </li>
        );
      })}
    </ul>
  );
}
