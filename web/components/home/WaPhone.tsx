"use client";

import { useEffect, useRef, type CSSProperties } from "react";
import { useI18n } from "@/lib/i18n";
import { str } from "@/lib/strings";
import styles from "./WaPhone.module.css";

// The WhatsApp bot on a phone: a worker types "truck chalata hoon" and Pesha replies with the first three results,
// exactly as the live API returned them (17 Dec 2026). Codes, titles and family names are official text, as published.
// Motion is CSS only, started when the phone scrolls into view; reduced motion shows the finished thread.

const QUERY = "truck chalata hoon";
const SLIP = "pesha-taupe.vercel.app/slip/?code=8332.0100";
const RESULTS: Array<{ code: string; title: string; family: string; eshram: boolean }> = [
  { code: "8332.0100", title: "Driver Truck", family: "8332 Heavy Truck and Lorry Drivers", eshram: true },
  { code: "8342.1201", title: "Dumper Operator/Dumper/Tipper Operator", family: "8342 Earth Moving and Related Plant Operators", eshram: false },
  { code: "8344.0201", title: "Fork Lift Truck Operator/Fork Lift Operator/Driver", family: "8344 Lifting Truck Operators", eshram: false },
];

const T = { inbound: 150, typing: 800, reply: 2000, match: 2400, slip: 3100 };

function Ticks() {
  return (
    <svg width="16" height="11" viewBox="0 0 16 11" fill="none" aria-hidden="true">
      <path d="M1 5.8 3.9 8.7 10.2 1.6M6.4 8.1l.6.6 6.3-7.1" stroke="#53BDEB" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

function StatusIcons() {
  return (
    <span className={styles.icons} aria-hidden="true">
      <svg width="18" height="12" viewBox="0 0 18 12" fill="currentColor">
        <rect x="0" y="8" width="3" height="4" rx="1" />
        <rect x="5" y="5.5" width="3" height="6.5" rx="1" />
        <rect x="10" y="3" width="3" height="9" rx="1" />
        <rect x="15" y="0" width="3" height="12" rx="1" />
      </svg>
      <svg width="16" height="12" viewBox="0 0 16 12" fill="currentColor">
        <path d="M8 2.6c2.3 0 4.4.9 5.9 2.4l1.1-1.2C13.2 2 10.7 1 8 1S2.8 2 1 3.8l1.1 1.2C3.6 3.5 5.7 2.6 8 2.6Zm0 3.2c1.4 0 2.7.5 3.6 1.4l1.1-1.2C11.5 4.9 9.8 4.2 8 4.2s-3.5.7-4.7 1.8l1.1 1.2c1-.9 2.2-1.4 3.6-1.4ZM8 9l2-2.2A3 3 0 0 0 8 6a3 3 0 0 0-2 .8L8 9Z" />
      </svg>
      <svg width="27" height="13" viewBox="0 0 27 13" fill="none">
        <rect x="0.5" y="0.5" width="23" height="12" rx="3.5" stroke="currentColor" opacity="0.4" />
        <rect x="2" y="2" width="17" height="9" rx="2" fill="currentColor" />
        <path d="M25 4.5v4c.8-.3 1.5-1 1.5-2s-.7-1.7-1.5-2Z" fill="currentColor" opacity="0.45" />
      </svg>
    </span>
  );
}

export function WaPhone() {
  const { t, lang } = useI18n();
  const other = lang === "hi" ? "en" : "hi";
  const thread = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = thread.current;
    if (!el) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches || !("IntersectionObserver" in window)) {
      el.classList.add(styles.done);
      return;
    }
    const io = new IntersectionObserver(
      (entries) => {
        for (const e of entries) {
          if (e.isIntersecting) {
            e.target.classList.add(styles.playing);
            io.unobserve(e.target);
          }
        }
      },
      { threshold: 0.15, rootMargin: "0px 0px -10% 0px" },
    );
    io.observe(el);
    return () => io.disconnect();
  }, []);

  const d = (ms: number): CSSProperties => ({ animationDelay: `${ms}ms` });

  return (
    <div className={styles.phone} role="img" aria-label={`${QUERY}: ${RESULTS.map((r) => `${r.code} ${r.title}`).join(", ")}`}>
      <div
        ref={thread}
        className={styles.screen}
        style={{ "--typing-at": `${T.typing}ms`, "--typing-len": `${T.reply - T.typing}ms` } as CSSProperties}
        aria-hidden="true"
      >
        <span className={styles.island} />
        <div className={styles.top}>
          <div className={styles.status}>
            <span>9:41</span>
            <StatusIcons />
          </div>
          <div className={styles.nav}>
            <svg className={styles.accent} width="12" height="20" viewBox="0 0 12 20" fill="none">
              <path d="M10 2 2 10l8 8" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
            <span className={styles.avatar} lang="hi">{str("APP_WORDMARK", "hi").slice(0, 1)}</span>
            <div className={styles.who}>
              <p className={styles.name}>
                {str("APP_WORDMARK", "en")} <span lang="hi">{str("APP_WORDMARK", "hi")}</span>
              </p>
              <span className={styles.presence}>
                <span className={styles.online}>{t("HM_WA_ONLINE")}</span>
                <span className={styles.typingWord}>{t("HM_WA_TYPING")}</span>
              </span>
            </div>
          </div>
        </div>

        <div className={styles.chat}>
          <span className={styles.date}>{t("HM_MOCK_TODAY")}</span>

          <div className={`${styles.play} ${styles.right}`} style={d(T.inbound)}>
            <div className={`${styles.bubble} ${styles.out} ${styles.tail}`} lang="en">
              {QUERY}
              <span className={styles.meta}>9:41 <Ticks /></span>
            </div>
          </div>

          <div className={styles.replyRow}>
            <span className={`${styles.typing} ${styles.bubble} ${styles.in} ${styles.tail}`} style={d(T.typing)}>
              <span className={styles.dot} />
              <span className={styles.dot} />
              <span className={styles.dot} />
            </span>
            <div className={`${styles.play} ${styles.bubble} ${styles.in} ${styles.tail}`} style={d(T.reply)}>
              <b>{t("WORKER_RESULT_HEAD")}</b>
              <span className={styles.alt} lang={other}>{str("WORKER_RESULT_HEAD", other)}</span>
              <span className={styles.meta}>9:41</span>
            </div>
          </div>

          <div className={styles.cards}>
            {RESULTS.map((r, i) => (
              <div key={r.code} className={`${styles.play} ${styles.card}`} style={d(T.match + i * 120)} lang="en">
                <span className={styles.badge}>
                  <b>{r.code.slice(0, 4)}</b>
                  <small>.{r.code.slice(5)}</small>
                </span>
                <span className={styles.cardText}>
                  <span className={styles.cardTitle}>{r.title}</span>
                  <span className={styles.cardFamily}>{r.family}</span>
                </span>
                {r.eshram && <span className={styles.tag}>{t("TAG_ESHRAM")}</span>}
              </div>
            ))}
          </div>

          <div className={`${styles.play} ${styles.left}`} style={d(T.slip)}>
            <div className={`${styles.bubble} ${styles.in}`}>
              <span className={styles.slipHead}>{t("BTN_SLIP")}</span>
              <span className={styles.link} lang="en">{SLIP}</span>
              <span className={styles.meta}>9:41</span>
            </div>
          </div>
        </div>

        <div className={styles.composer}>
          <svg width="22" height="22" viewBox="0 0 24 24" fill="none">
            <path d="M12 5v14M5 12h14" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
          </svg>
          <span className={styles.field} />
          <svg width="24" height="22" viewBox="0 0 24 22" fill="none">
            <path d="M3 7.5A2.5 2.5 0 0 1 5.5 5h2l1.6-2.2h5.8L16.5 5h2A2.5 2.5 0 0 1 21 7.5v9a2.5 2.5 0 0 1-2.5 2.5h-13A2.5 2.5 0 0 1 3 16.5v-9Z" stroke="currentColor" strokeWidth="1.8" />
            <circle cx="12" cy="12" r="3.6" stroke="currentColor" strokeWidth="1.8" />
          </svg>
          <svg width="18" height="24" viewBox="0 0 18 24" fill="none">
            <rect x="5" y="2" width="8" height="13" rx="4" stroke="currentColor" strokeWidth="1.8" />
            <path d="M2 11.5a7 7 0 0 0 14 0M9 18.5V22" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
          </svg>
          <span className={styles.home} />
        </div>
      </div>
    </div>
  );
}
