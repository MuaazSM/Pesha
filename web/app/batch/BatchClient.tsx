"use client";

import { useEffect, useRef, useState, type ChangeEvent, type FormEvent } from "react";
import { FamilyCode, OccupationCode } from "@/components/Code";
import { Notice } from "@/components/Notice";
import { SourceLine } from "@/components/SourceLine";
import { ApiError } from "@/lib/api";
import {
  BATCH_MAX_LINES,
  batch,
  needsCheck,
  tooLongLines,
  withSourceLines,
  type BatchResponse,
  type BatchRow,
  type BatchSource,
  type BatchStatus,
} from "@/lib/batch";
import { textLang, useI18n } from "@/lib/i18n";
import { searchHref } from "@/lib/links";
import { type StringKey } from "@/lib/strings";
import type { EmbedSource, FamilyResult } from "@/lib/types";
import noticeStyles from "@/components/Notice.module.css";
import { downloadCsv, firstColumn } from "./csv";
import styles from "./batch.module.css";

const DOWNLOAD_NAME = "nco-codes.csv";

const STATUS_KEY: Record<BatchStatus, StringKey> = {
  ok: "BATCH_STATUS_OK",
  low: "BATCH_STATUS_CHECK",
  degraded: "BATCH_STATUS_CHECK",
  skipped: "BATCH_STATUS_SKIPPED",
};

// A batch row's source -> the search page's source value, so the same fixed answer-source line is shown.
const SOURCE_ORDER: [BatchSource, EmbedSource][] = [
  ["api", "api"],
  ["cache", "cache"],
  ["keyword", "none"],
];

type Outcome =
  | { kind: "idle" }
  | { kind: "busy" }
  | { kind: "tooLong" }
  | { kind: "failed" }
  | { kind: "done"; response: BatchResponse };

/** Lines loaded from a CSV file: the textarea text they produced and the spreadsheet row of each line. */
type CsvSource = { text: string; rows: number[] };

/** The textarea's lines, without blank lines at the end. */
function splitLines(text: string): string[] {
  const lines = text.split(/\r\n|\r|\n/);
  while (lines.length > 0 && lines[lines.length - 1].trim() === "") lines.pop();
  return lines;
}

/**
 * The row number the user sees for each line: the spreadsheet row while the textarea still holds exactly what
 * was loaded from a CSV file, otherwise the 1-based textarea line (empty lines count).
 */
function sourceLines(lines: string[], text: string, csv: CsvSource | null): number[] {
  if (csv !== null && csv.text === text) return csv.rows.slice(0, lines.length);
  return lines.map((_, i) => i + 1);
}

/** A failure notice in the shared notice style, announced at once. */
function AlertNotice({ message }: { message: StringKey }) {
  const { t } = useI18n();
  return (
    <p className={`${noticeStyles.notice} ${noticeStyles.error}`} role="alert">
      {t(message)}
    </p>
  );
}

export function BatchClient() {
  const { t } = useI18n();
  const [text, setText] = useState("");
  const [csv, setCsv] = useState<CsvSource | null>(null);
  const [pending, setPending] = useState(false);
  const [outcome, setOutcome] = useState<Outcome>({ kind: "idle" });
  const controller = useRef<AbortController | null>(null);

  useEffect(() => () => controller.current?.abort(), []);

  const lines = splitLines(text);
  const tooMany = lines.length > BATCH_MAX_LINES;

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    const send = lines.slice(0, BATCH_MAX_LINES);
    if (send.length === 0 || pending) return;
    const rows = sourceLines(send, text, csv);
    if (tooLongLines(send, rows).length > 0) {
      setOutcome({ kind: "tooLong" });
      return;
    }
    controller.current?.abort();
    const current = new AbortController();
    controller.current = current;
    setPending(true);
    batch(send, current.signal)
      .then((response) => setOutcome({ kind: "done", response: withSourceLines(response, rows) }))
      .catch((error: unknown) => {
        if (current.signal.aborted) return;
        setOutcome(failure(error));
      })
      .finally(() => {
        if (!current.signal.aborted) setPending(false);
      });
  }

  function onFile(event: ChangeEvent<HTMLInputElement>) {
    const input = event.currentTarget;
    const file = input.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      if (typeof reader.result === "string") {
        const loaded = firstColumn(reader.result);
        const joined = loaded.lines.join("\n");
        setText(joined);
        setCsv({ text: joined, rows: loaded.rows });
      }
      input.value = "";
    };
    reader.readAsText(file, "utf-8");
  }

  return (
    <main className={styles.main}>
      <div className="container">
        <section className={styles.inputArea}>
          <h1 className={styles.title}>{t("BATCH_TITLE")}</h1>
          <p className={styles.sub}>{t("BATCH_SUB")}</p>
          <p id="batch-privacy" className={styles.small}>
            {t("PRIVACY")}
          </p>
          <form className={styles.form} onSubmit={onSubmit}>
            <label htmlFor="batch-lines" className={styles.label}>
              {t("BATCH_INPUT_LABEL")}
            </label>
            <textarea
              id="batch-lines"
              className={styles.input}
              aria-describedby="batch-privacy batch-limit"
              name="lines"
              rows={10}
              value={text}
              lang={textLang(text)}
              onChange={(e) => setText(e.target.value)}
              spellCheck={false}
              autoCorrect="off"
              autoCapitalize="off"
              autoComplete="off"
            />
            <p id="batch-limit" className={styles.small}>
              {t("BATCH_LIMIT")}
            </p>
            {tooMany && <Notice message="BATCH_TOO_MANY" />}
            <div className={styles.fileRow}>
              <label className={styles.fileButton}>
                <input
                  type="file"
                  accept=".csv,text/csv"
                  className="visually-hidden"
                  aria-describedby="batch-csv-hint"
                  onChange={onFile}
                />
                <span>{t("BATCH_OPEN_CSV")}</span>
              </label>
              <p id="batch-csv-hint" className={styles.small}>
                {t("BATCH_CSV_HINT")}
              </p>
            </div>
            <div>
              <button type="submit" className={styles.primary} disabled={pending}>
                {pending ? t("BATCH_RUNNING") : t("BTN_BATCH_RUN")}
              </button>
            </div>
          </form>
        </section>

        <section className={styles.results} aria-live="polite" aria-busy={pending}>
          {outcome.kind === "busy" && <Notice message="MSG_BUSY" />}
          {outcome.kind === "tooLong" && <AlertNotice message="BATCH_TOO_LONG" />}
          {outcome.kind === "failed" && <AlertNotice message="BATCH_FAILED" />}
          {outcome.kind === "done" && <Results response={outcome.response} pending={pending} />}
        </section>
      </div>
    </main>
  );
}

/** 429 -> the busy notice; too_long -> the length notice; any other failure -> the generic failure notice. */
function failure(error: unknown): Outcome {
  if (error instanceof ApiError && error.status === 429) return { kind: "busy" };
  if (error instanceof ApiError && error.code === "too_long") return { kind: "tooLong" };
  return { kind: "failed" };
}

function Results({ response, pending }: { response: BatchResponse; pending: boolean }) {
  const { t } = useI18n();
  const { rows } = response;
  const degraded = rows.some((row) => row.status === "degraded");
  const sources = SOURCE_ORDER.filter(([batchSource]) => rows.some((row) => row.embed_source === batchSource));

  return (
    <div className={`${styles.resultsInner} ${pending ? styles.pending : ""}`}>
      {degraded && <Notice message="MSG_DEGRADED" />}
      <div className={styles.summaryRow}>
        <p className={styles.summary}>
          {t("BATCH_SUMMARY_OK")} <span className={styles.count}>{response.n_ok}</span>
          {" · "}
          {t("BATCH_SUMMARY_CHECK")} <span className={styles.count}>{response.n_check}</span>
        </p>
        <button type="button" className={styles.secondary} onClick={() => downloadCsv(rows, DOWNLOAD_NAME)}>
          {t("BTN_BATCH_DOWNLOAD")}
        </button>
      </div>
      <div className={styles.tableWrap} role="region" aria-label={t("BATCH_TITLE")} tabIndex={0}>
        <table className={styles.table}>
          <thead>
            <tr>
              <th scope="col">{t("BATCH_COL_LINE")}</th>
              <th scope="col">{t("BATCH_COL_TEXT")}</th>
              <th scope="col">{t("BATCH_COL_FAMILY")}</th>
              <th scope="col">{t("BATCH_COL_OCCUPATION")}</th>
              <th scope="col">{t("BATCH_COL_STATUS")}</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <Row key={row.line} row={row} />
            ))}
          </tbody>
        </table>
      </div>
      {sources.map(([batchSource, source]) => (
        <SourceLine key={batchSource} source={source} />
      ))}
    </div>
  );
}

function FamilyLine({ family }: { family: FamilyResult }) {
  return (
    <span className={styles.pair}>
      <FamilyCode code={family.family_code} />{" "}
      <span className={styles.official} lang="en">
        {family.family_title}
      </span>
    </span>
  );
}

function Row({ row }: { row: BatchRow }) {
  const { t } = useI18n();
  const check = needsCheck(row.status);
  const [first, ...others] = row.families;
  const occupation = first?.occupations[0];
  const rowClass = check ? styles.check : row.status === "skipped" ? styles.skipped : "";

  return (
    <tr className={rowClass}>
      <td className={styles.lineCell}>{row.line}</td>
      <td className={styles.textCell}>
        <span className={styles.userText} lang={textLang(row.text)}>
          {row.text}
        </span>
        {row.status !== "skipped" && (
          <a className={styles.open} href={searchHref(row.text)}>
            {t("BATCH_OPEN_ROW")}
          </a>
        )}
      </td>
      <td>
        {first && <FamilyLine family={first} />}
        {check && others.length > 0 && (
          <ol className={styles.others} start={2}>
            {others.map((family) => (
              <li key={family.family_code}>
                <FamilyLine family={family} />
              </li>
            ))}
          </ol>
        )}
      </td>
      <td>
        {occupation && (
          <span className={styles.pair}>
            <OccupationCode code={occupation.code} />{" "}
            <span className={styles.official} lang="en">
              {occupation.title}
            </span>
          </span>
        )}
      </td>
      <td>
        <span className={`${styles.status} ${check ? styles.statusCheck : ""}`}>{t(STATUS_KEY[row.status])}</span>
      </td>
    </tr>
  );
}
