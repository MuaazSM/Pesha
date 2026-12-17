"use client";

import { useEffect, useState, type FormEvent, type KeyboardEvent } from "react";
import { Chips } from "@/components/Chips";
import { OccupationCode } from "@/components/Code";
import { InfoIcon, SearchIcon } from "@/components/Icons";
import { Apprenticeships } from "@/components/Apprenticeships";
import { Jobs } from "@/components/Jobs";
import { Schemes } from "@/components/Schemes";
import { Notice } from "@/components/Notice";
import { ApiError, search } from "@/lib/api";
import { LANDING_CHIPS } from "@/lib/examples";
import { textLang, useI18n } from "@/lib/i18n";
import { isStringKey } from "@/lib/strings";
import type { FamilyResult, OccupationHit, SearchResponse } from "@/lib/types";
import styles from "./worker.module.css";

const MAX_CHARS = 500;
/** Occupations shown from the closest family, most similar first (the server's order). */
const FIRST_FAMILY_SHOWN = 3;
/** Other families shown under "Not right?", one occupation each. */
const OTHER_FAMILIES_SHOWN = 2;

type Outcome = { kind: "idle" } | { kind: "busy" } | { kind: "failed" } | { kind: "done"; response: SearchResponse };

/** The page a worker uses alone, on a phone: one box, a few large codes, and a slip to take to registration. */
/** The API still reports scripts it has no test for; the page does not show that line. */
const HIDDEN_BANNER = "MSG_UNMEASURED";

export function WorkerClient() {
  const { t, setLang } = useI18n();
  const [text, setText] = useState("");
  const [pending, setPending] = useState(false);
  const [outcome, setOutcome] = useState<Outcome>({ kind: "idle" });
  const [asked, setAsked] = useState("");

  // Workers see Hindi first unless they chose a language before.
  useEffect(() => {
    let stored: string | null = null;
    try {
      stored = window.localStorage.getItem("pesha.lang");
    } catch {
      stored = null;
    }
    if (stored !== "en" && stored !== "hi") setLang("hi");
  }, [setLang]);

  // A link such as /me/?q=darzi opens with that text searched.
  useEffect(() => {
    const q = new URLSearchParams(window.location.search).get("q")?.trim();
    if (q) {
      setText(q);
      run(q);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function run(query: string) {
    const q = query.trim().slice(0, MAX_CHARS);
    setAsked(q);
    setPending(true);
    search({ q, compare: false })
      .then((response) => setOutcome({ kind: "done", response }))
      .catch((error: unknown) =>
        setOutcome(error instanceof ApiError && error.status === 429 ? { kind: "busy" } : { kind: "failed" }),
      )
      .finally(() => setPending(false));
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

  return (
    <main className={`container ${styles.main}`}>
      <h1 className={styles.title}>{t("WORKER_TITLE")}</h1>
      <p className={styles.sub}>{t("WORKER_SUB")}</p>

      <form className={styles.form} onSubmit={onSubmit} role="search">
        <label htmlFor="worker-q" className={styles.label}>
          {t("WORKER_LABEL")}
        </label>
        <textarea
          id="worker-q"
          className={styles.input}
          name="q"
          rows={3}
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
          aria-describedby="worker-privacy"
        />
        <button type="submit" className={styles.submit} disabled={pending}>
          <SearchIcon />
          <span>{t("WORKER_BTN")}</span>
        </button>
        <p id="worker-privacy" className={styles.privacy}>
          <InfoIcon size={18} />
          <span>{t("PRIVACY")}</span>
        </p>
      </form>

      <div className={styles.chips}>
        <Chips queries={LANDING_CHIPS} onPick={pick} />
      </div>

      <section className={styles.results} aria-live="polite" aria-busy={pending}>
        {outcome.kind === "busy" && <Notice message="MSG_BUSY" />}
        {outcome.kind === "failed" && <Notice message="MSG_SEARCH_FAILED" />}
        {outcome.kind === "done" && <Answer response={outcome.response} asked={asked} />}
      </section>

      <p className={styles.help}>{t("WORKER_HELP")}</p>
    </main>
  );
}

function Answer({ response, asked }: { response: SearchResponse; asked: string }) {
  const { t } = useI18n();
  const [first, ...others] = response.results;
  if (response.state === "empty") return <Notice message="MSG_EMPTY" />;
  if (!first) return <p className={styles.none}>{t("WORKER_NONE")}</p>;
  return (
    <>
      {response.notice && response.notice !== "MSG_EMPTY" && isStringKey(response.notice) && (
        <Notice message={response.notice} />
      )}
      {response.banners.filter((key) => key !== HIDDEN_BANNER).map((key) => (
        <Notice key={key} message={key} />
      ))}
      <h2 className={styles.resultHead}>{t("WORKER_RESULT_HEAD")}</h2>
      <p className={styles.resultSub}>{t("WORKER_RESULT_SUB")}</p>
      <a className={styles.jump} href="#work-help">
        {t("WORKER_JUMP_HELP")} <span aria-hidden="true">↓</span>
      </a>
      <ul className={styles.cards}>
        {first.occupations.slice(0, FIRST_FAMILY_SHOWN).map((hit) => (
          <WorkerCard key={hit.code} hit={hit} family={first} asked={asked} />
        ))}
      </ul>
      <div id="work-help" className={styles.help}>
        <Jobs familyCode={first.family_code} />
        <Apprenticeships familyCode={first.family_code} />
        <Schemes familyCode={first.family_code} />
      </div>
      {others.length > 0 && (
        <details className={styles.other}>
          <summary>{t("WORKER_OTHER")}</summary>
          <ul className={styles.cards}>
            {others.slice(0, OTHER_FAMILIES_SHOWN).flatMap((family) =>
              family.occupations.slice(0, 1).map((hit) => (
                <WorkerCard key={hit.code} hit={hit} family={family} asked={asked} />
              )),
            )}
          </ul>
        </details>
      )}
    </>
  );
}

function WorkerCard({ hit, family, asked }: { hit: OccupationHit; family: FamilyResult; asked: string }) {
  const { t } = useI18n();
  const slip = `/slip/?${new URLSearchParams({ code: hit.code, q: asked }).toString()}`;
  return (
    <li className={styles.card}>
      <OccupationCode code={hit.code} size="lg" />
      <h3 className={styles.cardTitle} lang="en">
        {hit.title}
      </h3>
      <p className={styles.cardFamily} lang="en">
        {family.family_title}
      </p>
      {hit.eshram && (
        <p className={styles.eshram}>
          <span className={styles.eshramTag}>{t("TAG_ESHRAM")}</span>
          <span lang="en">{hit.eshram.job_role}</span>
        </p>
      )}
      <a className={styles.pick} href={slip}>
        {t("WORKER_PICK")}
      </a>
    </li>
  );
}
