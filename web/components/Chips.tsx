import Link from "next/link";
import { searchHref } from "@/lib/links";
import { textLang } from "@/lib/i18n";
import styles from "./Chips.module.css";

interface Props {
  queries: string[];
  onPick?: (query: string) => void;
}

/** Example queries. As links they open the app; with onPick they fill and run the search in place. */
export function Chips({ queries, onPick }: Props) {
  return (
    <ul className={styles.chips}>
      {queries.map((query) => (
        <li key={query}>
          {onPick ? (
            <button type="button" className={styles.chip} lang={textLang(query)} onClick={() => onPick(query)}>
              {query}
            </button>
          ) : (
            <Link className={styles.chip} lang={textLang(query)} href={searchHref(query)}>
              {query}
            </Link>
          )}
        </li>
      ))}
    </ul>
  );
}
