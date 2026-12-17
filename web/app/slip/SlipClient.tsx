"use client";

import { useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import { ApiError, occupation } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import { langOf } from "@/lib/script";
import { str } from "@/lib/strings";
import type { OccupationRecord } from "@/lib/types";
import { OccupationCode } from "@/components/Code";
import { Apprenticeships } from "@/components/Apprenticeships";
import { Jobs } from "@/components/Jobs";
import { Notice } from "@/components/Notice";
import { Schemes } from "@/components/Schemes";
import { isNotFound, isOccupationCode, slipCode } from "./slipCode";
import styles from "./slip.module.css";

/** Today's date as numbers only (day/month/year), in the en-IN order. */
function todayNumeric(): string {
  return new Date().toLocaleDateString("en-IN", { day: "2-digit", month: "2-digit", year: "numeric" });
}

/** Reads ?code= and ?q=, fetches the occupation, and lays out one A5 slip. Rendered inside <Suspense>. */
export function SlipClient() {
  const params = useSearchParams();
  const code = slipCode(params.get("code"));
  const words = (params.get("q") ?? "").trim();
  const { t } = useI18n();
  const [record, setRecord] = useState<OccupationRecord | null>(null);
  const [missing, setMissing] = useState(false);
  const [failed, setFailed] = useState(false);
  const [date, setDate] = useState("");
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    setDate(todayNumeric());
  }, []);

  useEffect(() => {
    setMissing(false);
    setFailed(false);
    setRecord(null);
    // No code, or not shaped like an occupation code: nothing to look up, so say so instead of an empty slip.
    if (!isOccupationCode(code)) {
      setMissing(true);
      return;
    }
    let current = true;
    occupation(code)
      .then((value) => {
        if (current) setRecord(value);
      })
      .catch((error: unknown) => {
        if (!current) return;
        // A code the API does not know: say so. Other failures (network, server, busy): say to try again.
        if (isNotFound(error instanceof ApiError ? error.status : undefined)) setMissing(true);
        else setFailed(true);
      });
    return () => {
      current = false;
    };
  }, [code]);

  return (
    <main className={`container ${styles.main}`}>
      <div className={`slip-toolbar ${styles.toolbar}`}>
        <button type="button" className={styles.print} onClick={() => window.print()} disabled={!record}>
          {t("BTN_SLIP")}
        </button>
        <button
          type="button"
          className={styles.share}
          onClick={() => record && shareSlip(record).then((how) => setCopied(how === "copied"))}
          disabled={!record}
        >
          {t("BTN_SHARE")}
        </button>
      </div>
      {copied && (
        <p className={styles.copied} role="status">
          {t("LINK_COPIED")}
        </p>
      )}
      <article className={`slip-sheet ${styles.sheet}`}>
        <div className="slip-top">
          <span className="slip-app" aria-hidden="true">
            <span className="slip-app-en" lang="en">{str("APP_WORDMARK", "en")}</span>
            <span className="slip-app-hi" lang="hi">{str("APP_WORDMARK", "hi")}</span>
            <span className="slip-app-d">{t("APP_DESCRIPTOR")}</span>
          </span>
          <span className="visually-hidden">{t("APP_NAME")}</span>
          <span className="slip-date">{date}</span>
        </div>
        <h1 className="slip-heading">{t("SLIP_TITLE")}</h1>
        {missing && (
          <>
            <Notice message="SLIP_NOT_FOUND" tone="error" />
            <p>
              <a href="/me/">{t("NAV_WORKER")}</a>
            </p>
          </>
        )}
        {failed && <Notice message="SLIP_FAILED" tone="error" />}
        {record && (
          <>
            <p className="slip-show">{t("SLIP_SHOW")}</p>
            <div className="slip-code">
              <OccupationCode code={record.code} size="lg" />
            </div>
            <h2 className="slip-title" lang="en">
              {record.title}
            </h2>
            <p className="slip-path">
              <span lang="en">{record.division_title}</span> <span className="slip-sep" aria-hidden="true">›</span>{" "}
              <span className="slip-family-code">{record.family_code}</span> <span lang="en">{record.family_title}</span>
            </p>
            {record.description && (
              <p className="slip-description" lang="en" data-length={descriptionLength(record.description)}>
                {record.description}
              </p>
            )}
            {words && (
              <section className="slip-words">
                <h3 className="slip-label">{t("SLIP_WORDS")}</h3>
                <p className="slip-words-text" lang={langOf(words) ?? "en"}>
                  {words}
                </p>
              </section>
            )}
            <p className="slip-source">{t("SRC_LINE")}</p>
          </>
        )}
        <p className="slip-unofficial">{t("MSG_UNOFFICIAL")}</p>
      </article>
      {record && (
        <div className={styles.jobs}>
          <Schemes familyCode={record.family_code} />
          <Jobs familyCode={record.family_code} limit={5} />
          <Apprenticeships familyCode={record.family_code} limit={5} />
        </div>
      )}
    </main>
  );
}

/** Long official descriptions print smaller so the slip stays on one A5 page; the text itself is never shortened. */
function descriptionLength(text: string): "normal" | "long" | "very-long" {
  if (text.length > 1500) return "very-long";
  if (text.length > 900) return "long";
  return "normal";
}

/** Opens the phone's share menu (WhatsApp, SMS, …) with the code, its official title and a link to this slip.
 *  The link carries the code only, never the worker's own words. Where there is no share menu, copies the link. */
async function shareSlip(record: OccupationRecord): Promise<"shared" | "copied" | "none"> {
  const url = `${window.location.origin}/slip/?${new URLSearchParams({ code: record.code }).toString()}`;
  const text = `${record.code} ${record.title}`;
  try {
    if (typeof navigator.share === "function") {
      await navigator.share({ title: text, text, url });
      return "shared";
    }
    await navigator.clipboard.writeText(`${text}\n${url}`);
    return "copied";
  } catch {
    return "none";
  }
}
