"use client";

import { useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import { occupation } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import { langOf } from "@/lib/script";
import { str } from "@/lib/strings";
import type { OccupationRecord } from "@/lib/types";
import { OccupationCode } from "@/components/Code";
import styles from "./slip.module.css";

/** Today's date as numbers only (day/month/year), in the en-IN order. */
function todayNumeric(): string {
  return new Date().toLocaleDateString("en-IN", { day: "2-digit", month: "2-digit", year: "numeric" });
}

/** Reads ?code= and ?q=, fetches the occupation, and lays out one A5 slip. Rendered inside <Suspense>. */
export function SlipClient() {
  const params = useSearchParams();
  const code = params.get("code");
  const words = (params.get("q") ?? "").trim();
  const { t } = useI18n();
  const [record, setRecord] = useState<OccupationRecord | null>(null);
  const [date, setDate] = useState("");

  useEffect(() => {
    setDate(todayNumeric());
  }, []);

  useEffect(() => {
    if (!code) {
      setRecord(null);
      return;
    }
    let current = true;
    occupation(code)
      .then((value) => {
        if (current) setRecord(value);
      })
      .catch(() => {
        if (current) setRecord(null);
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
      </div>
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
        {record && (
          <>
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
    </main>
  );
}

/** Long official descriptions print smaller so the slip stays on one A5 page; the text itself is never shortened. */
function descriptionLength(text: string): "normal" | "long" | "very-long" {
  if (text.length > 1500) return "very-long";
  if (text.length > 900) return "long";
  return "normal";
}
