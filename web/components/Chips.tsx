"use client";

import Link from "next/link";
import { useId, useState } from "react";
import { useI18n } from "@/lib/i18n";
import { searchHref } from "@/lib/links";
import { langOf } from "@/lib/script";
import { ChevronIcon } from "./Icons";
import styles from "./Chips.module.css";

/** Chips shown below 720 px before "More examples". */
const FIRST_CHIPS = 6;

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
 *  in place. Urdu chips run right to left. Below 720 px only the first six show until "More examples" is pressed;
 *  every chip is always rendered and the extras are hidden by CSS, so nothing moves on hydration. */
export function Chips({ queries, onPick, label }: Props) {
  const { t } = useI18n();
  const listId = useId();
  const [more, setMore] = useState(false);
  const hasMore = queries.length > FIRST_CHIPS;
  return (
    <div className={styles.wrap}>
      <ul id={listId} className={`${styles.chips} ${more ? styles.showAll : ""}`} aria-label={label}>
        {queries.map((query, index) => {
          const lang = chipLang(query);
          const className = lang === "ur" ? `${styles.chip} ${styles.urdu}` : styles.chip;
          const dir = lang === "ur" ? "rtl" : undefined;
          const itemClass = index >= FIRST_CHIPS ? `${styles.item} ${styles.extra}` : styles.item;
          return (
            <li key={query} className={itemClass}>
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
      {hasMore && (
        <button
          type="button"
          className={`${styles.toggle} ${more ? styles.toggleOpen : ""}`}
          aria-expanded={more}
          aria-controls={listId}
          onClick={() => setMore((value) => !value)}
        >
          {more ? t("CHIPS_FEWER") : t("CHIPS_MORE")}
          <ChevronIcon size={18} />
        </button>
      )}
    </div>
  );
}
