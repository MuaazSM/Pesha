"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState, type FormEvent, type KeyboardEvent } from "react";
import { ApiError, search } from "@/lib/api";
import { APP_CHIPS } from "@/lib/examples";
import { searchHref } from "@/lib/links";
import { textLang, useI18n } from "@/lib/i18n";
import { isStringKey } from "@/lib/strings";
import type { SearchResponse } from "@/lib/types";
import { Chips } from "./Chips";
import { CompareColumns } from "./CompareColumns";
import { ColumnsIcon, SearchIcon } from "./Icons";
import { Notice } from "./Notice";
import { ResultList } from "./ResultList";
import { SourceLine } from "./SourceLine";
import styles from "./SearchApp.module.css";

const MAX_CHARS = 500;

interface Props {
  /** The `q` parameter, or null when the URL has none (nothing is searched then). */
  q: string | null;
  compare: boolean;
}

type Outcome = { kind: "idle" } | { kind: "busy" } | { kind: "failed" } | { kind: "done"; response: SearchResponse };

export function SearchApp({ q, compare }: Props) {
  const { t } = useI18n();
  const router = useRouter();
  const [text, setText] = useState(q ?? "");
  const [rerun, setRerun] = useState(0);
  const [pending, setPending] = useState(false);
  const [outcome, setOutcome] = useState<Outcome>({ kind: "idle" });

  useEffect(() => {
    setText(q ?? "");
  }, [q]);

  useEffect(() => {
    if (q === null) {
      setOutcome({ kind: "idle" });
      return;
    }
    const controller = new AbortController();
    setPending(true);
    search({ q, compare }, controller.signal)
      .then((response) => setOutcome({ kind: "done", response }))
      .catch((error: unknown) => {
        if (controller.signal.aborted) return;
        setOutcome(error instanceof ApiError && error.status === 429 ? { kind: "busy" } : { kind: "failed" });
      })
      .finally(() => {
        if (!controller.signal.aborted) setPending(false);
      });
    return () => controller.abort();
  }, [q, compare, rerun]);

  function run(query: string) {
    const trimmed = query.slice(0, MAX_CHARS);
    if (trimmed === q) {
      setRerun((n) => n + 1);
      return;
    }
    router.push(searchHref(trimmed, compare), { scroll: false });
  }

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    run(text);
  }

  function onKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault();
      run(text);
    }
  }

  function pick(query: string) {
    setText(query);
    run(query);
  }

  function toggleCompare() {
    router.replace(searchHref(q ?? "", !compare), { scroll: false });
  }

  return (
    <main className={styles.main}>
      <div className="container">
        <section className={styles.searchArea}>
          <h1 id="search-title" className={styles.tagline}>
            {t("TAGLINE")}
          </h1>
          <form className={styles.form} onSubmit={onSubmit} role="search">
            <div className={styles.field}>
              <textarea
                className={styles.input}
                aria-labelledby="search-title"
                aria-describedby="search-privacy search-count"
                name="q"
                rows={2}
                maxLength={MAX_CHARS}
                placeholder={t("PLACEHOLDER")}
                value={text}
                lang={textLang(text)}
                onChange={(e) => setText(e.target.value)}
                onKeyDown={onKeyDown}
                spellCheck={false}
                autoCorrect="off"
                autoCapitalize="off"
                autoComplete="off"
              />
              <span id="search-count" className={styles.count}>
                {text.length}/{MAX_CHARS}
              </span>
            </div>
            <button type="submit" className={styles.submit}>
              <SearchIcon />
              <span>{t("BTN_SEARCH")}</span>
            </button>
          </form>
          <p id="search-privacy" className={styles.privacy}>
            {t("PRIVACY")}
          </p>
          <Chips queries={APP_CHIPS} onPick={pick} />
        </section>

        <section className={styles.results} aria-live="polite" aria-busy={pending}>
          <Results outcome={outcome} compare={compare} pending={pending} onToggleCompare={toggleCompare} />
        </section>
      </div>
    </main>
  );
}


interface ResultsProps {
  outcome: Outcome;
  compare: boolean;
  pending: boolean;
  onToggleCompare: () => void;
}

function Results({ outcome, compare, pending, onToggleCompare }: ResultsProps) {
  const { t } = useI18n();
  if (outcome.kind === "busy") return <Notice message="MSG_BUSY" />;
  if (outcome.kind !== "done") return null;
  const { response } = outcome;
  const notice = isStringKey(response.notice) ? response.notice : null;
  const banners = response.banners.filter(isStringKey);
  const showCards = response.state !== "empty" && response.results.length > 0;
  const columns = compare && response.keyword_results !== null;

  return (
    <div className={`${styles.resultsInner} ${pending ? styles.pending : ""}`}>
      {notice && <Notice message={notice} />}
      {banners.map((key) => (
        <Notice key={key} message={key} />
      ))}
      {showCards &&
        (columns ? (
          <CompareColumns keyword={response.keyword_results ?? []} meaning={response.results} />
        ) : (
          <ResultList key={response.query.normalized} results={response.results} />
        ))}
      {showCards && (
        <>
          <div className={styles.toolbar}>
            <button type="button" className={styles.compare} aria-pressed={compare} onClick={onToggleCompare}>
              <ColumnsIcon />
              <span>{t("LNK_COMPARE")}</span>
            </button>
          </div>
          <SourceLine source={response.embed_source} />
        </>
      )}
    </div>
  );
}
