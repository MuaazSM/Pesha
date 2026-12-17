"use client";

import { useRouter } from "next/navigation";
import { useEffect, useRef, useState, type FormEvent, type KeyboardEvent } from "react";
import { ApiError, search } from "@/lib/api";
import { APP_CHIPS } from "@/lib/examples";
import { searchHref } from "@/lib/links";
import { textLang, useI18n } from "@/lib/i18n";
import { isStringKey } from "@/lib/strings";
import type { SearchResponse } from "@/lib/types";
import { Chips } from "./Chips";
import { CompareColumns } from "./CompareColumns";
import { ColumnsIcon, InfoIcon, SearchIcon } from "./Icons";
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
  const inputRef = useRef<HTMLTextAreaElement>(null);

  // An empty search returns focus to the box.
  useEffect(() => {
    if (outcome.kind === "done" && outcome.response.state === "empty") inputRef.current?.focus();
  }, [outcome]);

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
      <section className={styles.searchBand}>
        <div className="container">
          <div className={styles.searchArea}>
            <h1 id="search-title" className={styles.tagline}>
              {t("TAGLINE")}
            </h1>
            <form className={styles.form} onSubmit={onSubmit} role="search">
              <div className={styles.box}>
                <div className={styles.field}>
                  <textarea
                    ref={inputRef}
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
                <button type="submit" className={`${styles.submit} ${pending ? styles.wait : ""}`}>
                  <SearchIcon />
                  <span>{t("BTN_SEARCH")}</span>
                </button>
              </div>
            </form>
            <p id="search-privacy" className={styles.privacy}>
              <InfoIcon size={18} className={styles.privacyIcon} />
              <span>{t("PRIVACY")}</span>
            </p>
            <div className={styles.chips}>
              <Chips queries={APP_CHIPS} onPick={pick} />
            </div>
          </div>
        </div>
      </section>

      <section className={styles.results} aria-live="polite" aria-busy={pending}>
        <div className="container">
          {pending && (
            <div className={styles.progress} aria-hidden="true">
              <span />
            </div>
          )}
          <Results outcome={outcome} compare={compare} pending={pending} onToggleCompare={toggleCompare} />
        </div>
      </section>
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
  // Busy and failed show no results, so an old answer is never mistaken for this query's.
  if (outcome.kind === "busy") return <Notice message="MSG_BUSY" />;
  if (outcome.kind === "failed") return <Notice message="MSG_SEARCH_FAILED" alert />;
  if (outcome.kind !== "done") return null;
  const { response } = outcome;
  const notice = isStringKey(response.notice) ? response.notice : null;
  // The API still reports scripts it has no test for; the page does not show that line.
  const banners = response.banners.filter(isStringKey).filter((key) => key !== "MSG_UNMEASURED");
  const showCards = response.state !== "empty" && response.results.length > 0;
  const columns = compare && response.keyword_results !== null;
  const confident = response.state === "ok";
  // Keyword-only answers have nothing to compare against.
  const canCompare = response.state !== "degraded" && response.state !== "loading";
  const hasNotices = notice !== null || banners.length > 0;

  const compareLink = canCompare && (
    <button type="button" className={styles.compare} aria-pressed={compare} onClick={onToggleCompare}>
      <ColumnsIcon size={18} />
      <span>{t("LNK_COMPARE")}</span>
    </button>
  );

  return (
    <div className={`${styles.layout} ${columns ? styles.layoutCompare : ""} ${pending ? styles.pending : ""}`}>
      {hasNotices && (
        <div className={styles.notices}>
          {notice && <Notice message={notice} />}
          {banners.map((key) => (
            <Notice key={key} message={key} />
          ))}
        </div>
      )}
      {showCards && (
        <aside className={styles.meta}>
          {!columns && <SourceLine source={response.embed_source} />}
          {compareLink}
          <p className={styles.srcLine}>{t("SRC_LINE")}</p>
        </aside>
      )}
      {showCards && (
        <div className={styles.list}>
          {columns ? (
            <CompareColumns
              keyword={response.keyword_results ?? []}
              meaning={response.results}
              compact
              meaningSource={response.embed_source}
              confident={confident}
            />
          ) : (
            <ResultList key={response.query.normalized} results={response.results} confident={confident} />
          )}
        </div>
      )}
    </div>
  );
}
