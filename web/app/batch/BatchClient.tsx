"use client";

import { useEffect, useRef, useState, type ChangeEvent, type FormEvent, type ReactNode } from "react";
import { FamilyCode, OccupationCode } from "@/components/Code";
import { Notice } from "@/components/Notice";
import { SourceLine } from "@/components/SourceLine";
import { ApiError } from "@/lib/api";
import { BATCH_EXAMPLE_LINES } from "@/lib/examples";
import {
  BATCH_MAX_CHARS,
  BATCH_MAX_LINES,
  batch,
  charCount,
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
import type { EmbedSource, EshramCode, FamilyResult, OccupationHit } from "@/lib/types";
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

// Inline stroke icons from the design (24 grid, currentColor), decorative only.
function Icon({ children }: { children: ReactNode }) {
  return (
    <svg className={styles.icon} viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      {children}
    </svg>
  );
}

const CheckMark = () => (
  <Icon>
    <path d="M5 12.5l4.5 4.5L19 7.5" />
  </Icon>
);
const Caution = () => (
  <Icon>
    <path d="M12 4.5l8.5 15h-17z" />
    <path d="M12 10.5v4M12 17.3v.2" />
  </Icon>
);
const Dash = () => (
  <Icon>
    <path d="M7 12h10" />
  </Icon>
);
const Upload = () => (
  <Icon>
    <path d="M12 15.5V4.5M7.5 9L12 4.5 16.5 9" />
    <path d="M4.5 15v4.5h15V15" />
  </Icon>
);
const Download = () => (
  <Icon>
    <path d="M12 4.5v11M7.5 11L12 15.5 16.5 11" />
    <path d="M4.5 15v4.5h15V15" />
  </Icon>
);
const Info = () => (
  <Icon>
    <circle cx="12" cy="12" r="8.5" />
    <path d="M12 11v5.5M12 7.8v.2" />
  </Icon>
);

/** A failure notice in the batch error style, announced at once. */
function AlertNotice({ message }: { message: StringKey }) {
  const { t } = useI18n();
  return (
    <div className={styles.alert} role="alert">
      <Caution />
      <p>{t(message)}</p>
    </div>
  );
}

export function BatchClient() {
  const { t } = useI18n();
  const [text, setText] = useState("");
  const [csv, setCsv] = useState<CsvSource | null>(null);
  const [pending, setPending] = useState(false);
  const [outcome, setOutcome] = useState<Outcome>({ kind: "idle" });
  const controller = useRef<AbortController | null>(null);
  const gutter = useRef<HTMLDivElement | null>(null);

  useEffect(() => () => controller.current?.abort(), []);

  const lines = splitLines(text);
  const tooMany = lines.length > BATCH_MAX_LINES;
  const tooLong = outcome.kind === "tooLong";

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

  // Example lines replace the textarea; line numbers then follow the textarea, not an earlier CSV file.
  function onExample() {
    setText(BATCH_EXAMPLE_LINES.join("\n"));
    setCsv(null);
  }

  // The gutter numbers every textarea line (empty ones too) and marks lines over the length limit.
  const allLines = text.split(/\r\n|\r|\n/);

  return (
    <main className={styles.main}>
      <div className="container">
        <div className={styles.layout}>
          <header className={styles.head}>
            <h1 className={styles.title}>{t("BATCH_TITLE")}</h1>
            <p className={styles.sub}>{t("BATCH_SUB")}</p>
          </header>

          <form className={styles.form} onSubmit={onSubmit}>
            {outcome.kind === "busy" && <Notice message="MSG_BUSY" />}
            {tooLong && <AlertNotice message="BATCH_TOO_LONG" />}
            {outcome.kind === "failed" && <AlertNotice message="BATCH_FAILED" />}
            <div>
              <label htmlFor="batch-lines" className={styles.label}>
                {t("BATCH_INPUT_LABEL")}
              </label>
              <div className={`${styles.editor} ${tooLong ? styles.editorInvalid : ""}`}>
                <div className={styles.gutter} ref={gutter} aria-hidden="true">
                  {allLines.map((line, i) =>
                    charCount(line) > BATCH_MAX_CHARS ? (
                      <b key={i}>{i + 1} !</b>
                    ) : (
                      <span key={i}>{i + 1}</span>
                    ),
                  )}
                </div>
                <textarea
                  id="batch-lines"
                  className={styles.input}
                  aria-describedby="batch-privacy batch-limit"
                  aria-invalid={tooLong || undefined}
                  name="lines"
                  rows={9}
                  value={text}
                  lang={textLang(text)}
                  onChange={(e) => setText(e.target.value)}
                  onScroll={(e) => {
                    if (gutter.current) gutter.current.scrollTop = e.currentTarget.scrollTop;
                  }}
                  spellCheck={false}
                  autoCorrect="off"
                  autoCapitalize="off"
                  autoComplete="off"
                />
              </div>
              <p id="batch-limit" className={styles.limit}>
                {t("BATCH_LIMIT")}
              </p>
            </div>
            {tooMany && <Notice message="BATCH_TOO_MANY" />}
            <div className={styles.actions}>
              <button
                type="submit"
                className={`${styles.primary} ${pending ? styles.wait : ""}`}
                aria-disabled={pending || undefined}
                disabled={pending}
              >
                {pending ? t("BATCH_RUNNING") : t("BTN_BATCH_RUN")}
              </button>
              {pending && (
                <div className={styles.progress} aria-hidden="true">
                  <span />
                </div>
              )}
              <label className={styles.fileButton}>
                <input
                  type="file"
                  accept=".csv,text/csv"
                  className="visually-hidden"
                  aria-describedby="batch-csv-hint"
                  onChange={onFile}
                />
                <Upload />
                <span>{t("BATCH_OPEN_CSV")}</span>
              </label>
              <button type="button" className={styles.exampleButton} onClick={onExample}>
                {t("BTN_BATCH_EXAMPLE")}
              </button>
            </div>
          </form>

          <aside className={styles.aside}>
            <div className={styles.asideBlock}>
              <p className={styles.asideTitle} aria-hidden="true">
                <Upload />
                {t("BATCH_OPEN_CSV")}
              </p>
              <p id="batch-csv-hint" className={styles.small}>
                {t("BATCH_CSV_HINT")}
              </p>
            </div>
            <div className={styles.asideRule}>
              <p id="batch-privacy" className={styles.privacy}>
                <Info />
                {t("PRIVACY")}
              </p>
            </div>
          </aside>
        </div>

        <section className={styles.results} aria-live="polite" aria-busy={pending}>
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
      <div className={styles.summaryBar}>
        <p className={styles.summary} role="status">
          <span className={`${styles.sum} ${styles.sumOk}`}>
            <CheckMark />
            {t("BATCH_SUMMARY_OK")} <b>{response.n_ok}</b>
          </span>
          <span className={`${styles.sum} ${styles.sumCheck}`}>
            <Caution />
            {t("BATCH_SUMMARY_CHECK")} <b>{response.n_check}</b>
          </span>
        </p>
        <button type="button" className={styles.download} onClick={() => downloadCsv(rows, DOWNLOAD_NAME)}>
          <Download />
          {t("BTN_BATCH_DOWNLOAD")}
        </button>
      </div>

      <div className={styles.tableWrap}>
        <table className={styles.table}>
          <thead>
            <tr>
              <th scope="col" className={styles.colLine}>
                {t("BATCH_COL_LINE")}
              </th>
              <th scope="col" className={styles.colText}>
                {t("BATCH_COL_TEXT")}
              </th>
              <th scope="col" className={styles.colFamily}>
                {t("BATCH_COL_FAMILY")}
              </th>
              <th scope="col" className={styles.colOccupation}>
                {t("BATCH_COL_OCCUPATION")}
              </th>
              <th scope="col" className={styles.colEshram}>
                {t("BATCH_COL_ESHRAM")}
              </th>
              <th scope="col" className={styles.colStatus}>
                {t("BATCH_COL_STATUS")}
              </th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <TableRow key={row.line} row={row} />
            ))}
          </tbody>
        </table>
      </div>

      <ol className={styles.cards}>
        {rows.map((row) => (
          <RowCard key={row.line} row={row} />
        ))}
      </ol>

      <div className={styles.sources}>
        <p className={styles.small}>{t("SRC_LINE")}</p>
        {sources.map(([batchSource, source]) => (
          <SourceLine key={batchSource} source={source} />
        ))}
      </div>
    </div>
  );
}

function StatusPill({ status }: { status: BatchStatus }) {
  const { t } = useI18n();
  const check = needsCheck(status);
  const tone = check ? styles.stCheck : status === "skipped" ? styles.stSkipped : styles.stOk;
  return (
    <span className={`${styles.status} ${tone}`}>
      {check ? <Caution /> : status === "skipped" ? <Dash /> : <CheckMark />}
      {t(STATUS_KEY[status])}
    </span>
  );
}

function UserText({ text }: { text: string }) {
  return (
    <span className={styles.userText} lang={textLang(text)} dir="auto">
      {text}
    </span>
  );
}

function FamilyValue({ family }: { family: FamilyResult }) {
  return (
    <div className={styles.value}>
      <FamilyCode code={family.family_code} />
      <span className={styles.official} lang="en">
        {family.family_title}
      </span>
    </div>
  );
}

/** The next two families on a row that needs checking, numbered 2 and 3. */
function NextFamilies({ families }: { families: FamilyResult[] }) {
  if (families.length === 0) return null;
  return (
    <ol className={styles.next}>
      {families.map((family, i) => (
        <li key={family.family_code}>
          <span className={styles.nextRank} aria-hidden="true">
            {i + 2}
          </span>
          <span className={styles.nextBody}>
            <FamilyCode code={family.family_code} />{" "}
            <span className={styles.official} lang="en">
              {family.family_title}
            </span>
          </span>
        </li>
      ))}
    </ol>
  );
}

/** e-Shram job role as listed for this code; screen readers hear "On the e-Shram list as <role>". */
function EshramTag({ jobRole }: { jobRole: string }) {
  const { t } = useI18n();
  return (
    <span className={styles.eshram}>
      <span className={styles.eshramLabel} aria-hidden="true">
        {t("TAG_ESHRAM")}
      </span>
      <span className="visually-hidden">{t("TAG_ESHRAM_SR")} </span>
      <span className={styles.eshramRole} lang="en">
        {jobRole}
      </span>
    </span>
  );
}

/** The top family's occupations, most similar to the line first (vector similarity, not a measured pick). */
function OccupationList({ hits }: { hits: OccupationHit[] }) {
  if (hits.length === 0) return <Empty />;
  return (
    <ul className={styles.eshramList}>
      {hits.map((hit) => (
        <li key={hit.code} className={styles.eshramItem}>
          <OccupationCode code={hit.code} size="sm" />
          <span className={styles.official} lang="en">
            {hit.title}
          </span>
        </li>
      ))}
    </ul>
  );
}

/** Every e-Shram code of the top family, in code order, one per line: the code, then the e-Shram tag. */
function EshramList({ codes }: { codes: EshramCode[] }) {
  if (codes.length === 0) return <Empty />;
  return (
    <ul className={styles.eshramList}>
      {codes.map((item) => (
        <li key={item.code} className={styles.eshramItem}>
          <OccupationCode code={item.code} size="sm" />
          <EshramTag jobRole={item.job_role} />
        </li>
      ))}
    </ul>
  );
}

function Empty() {
  return (
    <span className={styles.empty} aria-hidden="true">
      —
    </span>
  );
}

function rowTone(status: BatchStatus): string {
  if (needsCheck(status)) return styles.check;
  return status === "skipped" ? styles.skipped : "";
}

function TableRow({ row }: { row: BatchRow }) {
  const { t } = useI18n();
  const check = needsCheck(row.status);
  const [first, ...others] = row.families;
  const occupations = first?.occupations ?? [];

  return (
    <tr className={rowTone(row.status)}>
      <td className={styles.lineCell}>{row.line}</td>
      <td>{row.status === "skipped" ? <Empty /> : <UserText text={row.text} />}</td>
      <td>
        {first ? <FamilyValue family={first} /> : <Empty />}
        {check && <NextFamilies families={others} />}
      </td>
      <td><OccupationList hits={occupations} /></td>
      <td><EshramList codes={row.eshram_codes} /></td>
      <td>
        <div className={styles.statusCell}>
          <StatusPill status={row.status} />
          {row.status !== "skipped" && (
            <a className={styles.open} href={searchHref(row.text)}>
              {t("BATCH_OPEN_ROW")}
            </a>
          )}
        </div>
      </td>
    </tr>
  );
}

/** Below 720 px each row is a card: line and status, the text, then family, occupation and e-Shram code. */
function RowCard({ row }: { row: BatchRow }) {
  const { t } = useI18n();
  const check = needsCheck(row.status);
  const [first, ...others] = row.families;
  const occupations = first?.occupations ?? [];

  return (
    <li className={`${styles.card} ${rowTone(row.status)}`}>
      <div className={styles.cardHead}>
        <span className={styles.cardLine}>
          {t("BATCH_COL_LINE")} {row.line}
        </span>
        <StatusPill status={row.status} />
      </div>
      {row.status !== "skipped" && (
        <>
          <p className={styles.cardText}>
            <UserText text={row.text} />
          </p>
          {first && (
            <>
              <p className={styles.key}>{t("BATCH_COL_FAMILY")}</p>
              <FamilyValue family={first} />
              {check && <NextFamilies families={others} />}
            </>
          )}
          {occupations.length > 0 && (
            <>
              <p className={styles.key}>{t("BATCH_COL_OCCUPATION")}</p>
              <OccupationList hits={occupations} />
            </>
          )}
          <p className={styles.key}>{t("BATCH_COL_ESHRAM")}</p>
          <EshramList codes={row.eshram_codes} />
          <a className={styles.cardOpen} href={searchHref(row.text)}>
            {t("BATCH_OPEN_ROW")}
          </a>
        </>
      )}
    </li>
  );
}
