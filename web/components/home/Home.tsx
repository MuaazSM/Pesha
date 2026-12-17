"use client";

import { useRouter } from "next/navigation";
import { useEffect, useRef, useState, type FormEvent, type ReactNode } from "react";
import { evalReport } from "@/lib/api";
import { APP_CHIPS, LANDING_CHIPS } from "@/lib/examples";
import { README_URL } from "@/lib/links";
import { textLang, useI18n } from "@/lib/i18n";
import type { StringKey } from "@/lib/strings";
import type { EvalReport, Proportion } from "@/lib/types";
import { SiteHeader } from "../SiteHeader";
import styles from "./Home.module.css";

const MAX_CHARS = 500;

// A real result, checked against the live tool: this query returns 8332.0100 first.
const MOCK_QUERY = "truck chalata hoon";
const MOCK_CODE = "8332.0100";
const MOCK_TITLE = "Driver Truck";
const MOCK_FAMILY = "Heavy Truck and Lorry Drivers";

const GETS: { title: StringKey; body: StringKey; icon: ReactNode }[] = [
  { title: "HM_G1_T", body: "HM_G1_B", icon: <IconSpeak /> },
  { title: "HM_G2_T", body: "HM_G2_B", icon: <IconCode /> },
  { title: "HM_G3_T", body: "HM_G3_B", icon: <IconSlip /> },
  { title: "HM_G4_T", body: "HM_G4_B", icon: <IconBag /> },
  { title: "HM_G5_T", body: "HM_G5_B", icon: <IconShield /> },
  { title: "HM_P4_T", body: "HM_P4_B", icon: <IconLock /> },
];

const STEPS: { title: StringKey; body: StringKey; icon: ReactNode }[] = [
  { title: "HM_S1_T", body: "HM_S1_B", icon: <IconSpeak /> },
  { title: "HM_S2_T", body: "HM_S2_B", icon: <IconList /> },
  { title: "HM_S3_T", body: "HM_S3_B", icon: <IconSlip /> },
];

const DOORS: { title: StringKey; body: StringKey; link: StringKey; href: string; icon: ReactNode }[] = [
  { title: "HM_D2_T", body: "HM_D2_B", link: "HM_D2_L", href: "/search/", icon: <IconDesk /> },
  { title: "HM_D3_T", body: "HM_D3_B", link: "HM_D3_L", href: "/batch/", icon: <IconList /> },
  { title: "HM_D4_T", body: "HM_D4_B", link: "HM_D4_L", href: "/browse/", icon: <IconBook /> },
];

const PROMISES: { title: StringKey; body: StringKey; icon: ReactNode }[] = [
  { title: "HM_P1_T", body: "HM_P1_B", icon: <IconSpark /> },
  { title: "HM_P2_T", body: "HM_P2_B", icon: <IconBook /> },
  { title: "HM_P3_T", body: "HM_P3_B", icon: <IconSpeak /> },
  { title: "HM_P5_T", body: "HM_P5_B", icon: <IconHeart /> },
  { title: "HM_P6_T", body: "HM_P6_B", icon: <IconCheck /> },
];

const VISION: { title: StringKey; body: StringKey; icon: ReactNode }[] = [
  { title: "HM_V1_T", body: "HM_V1_B", icon: <IconShield /> },
  { title: "HM_V2_T", body: "HM_V2_B", icon: <IconSpark /> },
  { title: "HM_V3_T", body: "HM_V3_B", icon: <IconBag /> },
];

const FAQ: { q: StringKey; a: StringKey }[] = [
  { q: "HM_FAQ_Q1", a: "HM_FAQ_A1" },
  { q: "HM_FAQ_Q2", a: "HM_FAQ_A2" },
  { q: "HM_FAQ_Q3", a: "HM_FAQ_A3" },
  { q: "HM_FAQ_Q4", a: "HM_FAQ_A4" },
];

function workerHref(q: string): string {
  return `/me/?q=${encodeURIComponent(q.trim())}`;
}

/** The landing page, laid out like a public-service portal: hero with a phone showing a real result, a hashtag band,
 *  what a worker gets, three steps, about, organisations, measured results from /api/eval, and questions.
 *  Content is visible without scripts; scripts only add a fade as sections scroll in. */
export function Home() {
  const { t } = useI18n();
  const root = useRef<HTMLDivElement>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    const node = root.current;
    if (!node || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    if (typeof IntersectionObserver === "undefined") return;
    setReady(true);
    const reveal = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (entry.isIntersecting) {
            entry.target.setAttribute("data-in", "");
            reveal.unobserve(entry.target);
          }
        }
      },
      { rootMargin: "0px 0px -8% 0px" },
    );
    const watch = () => node.querySelectorAll("[data-reveal]:not([data-in])").forEach((el) => reveal.observe(el));
    watch();
    const added = new MutationObserver(watch);
    added.observe(node, { childList: true, subtree: true });
    return () => {
      reveal.disconnect();
      added.disconnect();
    };
  }, []);

  return (
    <div ref={root} className={`${styles.page} ${ready ? styles.ready : ""}`}>
      <SiteHeader />
      <main>
        <Hero />

        <section className={styles.band}>
          <div className={`${styles.wrap} ${styles.bandInner}`}>
            <p className={styles.hashtag}>{t("HM_HASHTAG")}</p>
            <p className={styles.bandLine}>{t("HM_BAND_LINE")}</p>
            <a className={styles.greenBtn} href="/me/">
              {t("HM_CTA")} <Arrow />
            </a>
          </div>
        </section>

        <section className={styles.section}>
          <div className={styles.wrap}>
            <header className={styles.head} data-reveal="">
              <p className={styles.kick}>{t("HM_GET_KICK")}</p>
              <h2 className={styles.title}>
                {t("HM_GET_A")} <span className={styles.green}>{t("HM_GET_B")}</span>
              </h2>
            </header>
            <ul className={styles.cats}>
              {GETS.map((g) => (
                <li key={g.title} className={styles.cat} data-reveal="">
                  <span className={styles.catIcon}>{g.icon}</span>
                  <h3>{t(g.title)}</h3>
                  <p>{t(g.body)}</p>
                </li>
              ))}
            </ul>
          </div>
        </section>

        <section className={styles.how}>
          <div className={styles.wrap}>
            <header className={`${styles.head} ${styles.center}`} data-reveal="">
              <p className={styles.kick}>{t("HM_HOW_KICK")}</p>
              <h2 className={styles.title}>
                {t("HM_HOW_A")}
                <br />
                <span className={styles.green}>{t("HM_HOW_B")}</span>
              </h2>
            </header>
            <ol className={styles.steps}>
              {STEPS.map((s, i) => (
                <li key={s.title} className={styles.step} data-reveal="">
                  <span className={styles.stepNum} lang="en">
                    {i + 1}
                  </span>
                  <span className={styles.stepIcon}>{s.icon}</span>
                  <h3>{t(s.title)}</h3>
                  <p>{t(s.body)}</p>
                  {i < STEPS.length - 1 && (
                    <span className={styles.chev} aria-hidden="true">
                      <svg viewBox="0 0 24 24">
                        <path d="M9 5l7 7-7 7" />
                      </svg>
                    </span>
                  )}
                </li>
              ))}
            </ol>
          </div>
        </section>

        <section className={styles.section}>
          <div className={`${styles.wrap} ${styles.about}`}>
            <div className={styles.aboutText} data-reveal="">
              <p className={styles.kick}>{t("HM_ABOUT_KICK")}</p>
              <h2 className={`${styles.title} ${styles.green}`}>
                {t("HM_VISION_A")} {t("HM_VISION_B")}
              </h2>
              <p>{t("HM_VISION_SUB")}</p>
              <p>{t("LP_ONEMODEL_BODY")}</p>
              <a className={styles.outlineBtn} href={README_URL} rel="noreferrer">
                {t("LNK_README")} <Arrow />
              </a>
            </div>
            <div className={styles.media} data-reveal="">
              <div className={styles.mediaFrame} aria-hidden="true" />
              <ul className={styles.mediaCard}>
                {VISION.map((v) => (
                  <li key={v.title}>
                    <span className={styles.catIcon}>{v.icon}</span>
                    <div>
                      <h3>{t(v.title)}</h3>
                      <p>{t(v.body)}</p>
                    </div>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </section>

        <section className={`${styles.section} ${styles.tinted}`} id="orgs">
          <div className={styles.wrap}>
            <header className={styles.head} data-reveal="">
              <p className={styles.kick}>{t("HM_DOORS_KICK")}</p>
              <h2 className={styles.title}>{t("HM_DOORS_TITLE")}</h2>
              <p className={styles.lede}>{t("HM_DOORS_SUB")}</p>
            </header>
            <ul className={styles.doors}>
              {DOORS.map((d) => (
                <li key={d.title} className={styles.door} data-reveal="">
                  <span className={styles.catIcon}>{d.icon}</span>
                  <h3>{t(d.title)}</h3>
                  <p>{t(d.body)}</p>
                  <a className={styles.textLink} href={d.href}>
                    {t(d.link)} <Arrow />
                  </a>
                </li>
              ))}
            </ul>
          </div>
        </section>

        <Impact />

        <section className={styles.faq}>
          <div className={`${styles.wrap} ${styles.faqGrid}`}>
            <FaqArt />
            <div data-reveal="">
              <p className={styles.kick}>{t("HM_FAQ_KICK")}</p>
              <h2 className={styles.title}>{t("HM_FAQ_TITLE")}</h2>
              <div className={styles.accordion}>
                {FAQ.map((f) => (
                  <details key={f.q} className={styles.qa}>
                    <summary>
                      <span>{t(f.q)}</span>
                      <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
                        <path d="M6 9l6 6 6-6" />
                      </svg>
                    </summary>
                    <p>{t(f.a)}</p>
                  </details>
                ))}
              </div>
              <a className={styles.outlineBtn} href={README_URL} rel="noreferrer">
                {t("LNK_README")} <Arrow />
              </a>
            </div>
          </div>
        </section>
      </main>
    </div>
  );
}

function Arrow() {
  return (
    <svg className={styles.arrow} viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <path d="M5 12h14M13 6l6 6-6 6" />
    </svg>
  );
}

function Hero() {
  const { t } = useI18n();
  const router = useRouter();
  const [text, setText] = useState("");

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    router.push(text.trim() ? workerHref(text) : "/me/");
  }

  return (
    <section className={styles.hero}>
      <div className={styles.blob} aria-hidden="true" />
      <div className={styles.skyline} aria-hidden="true">
        <span /><span /><span /><span /><span /><span /><span />
      </div>
      <div className={`${styles.wrap} ${styles.heroGrid}`}>
        <div className={styles.heroText}>
          <p className={`${styles.kicker} ${styles.rise}`}>{t("HM_KICKER")}</p>
          <h1 className={`${styles.heroTitle} ${styles.rise}`}>
            {t("HM_TITLE_A")} <span className={styles.green}>{t("HM_TITLE_B")}</span>
          </h1>
          <p className={`${styles.heroSub} ${styles.rise}`}>{t("HM_SUB")}</p>
          <form className={`${styles.heroForm} ${styles.rise}`} onSubmit={onSubmit} role="search">
            <label htmlFor="hero-q" className="visually-hidden">
              {t("TAGLINE")}
            </label>
            <input
              id="hero-q"
              type="text"
              name="q"
              className={styles.heroInput}
              maxLength={MAX_CHARS}
              placeholder={t("PLACEHOLDER")}
              value={text}
              lang={textLang(text)}
              dir="auto"
              onChange={(e) => setText(e.target.value)}
              spellCheck={false}
              autoCorrect="off"
              autoCapitalize="off"
              autoComplete="off"
            />
            <button type="submit" className={styles.orangeBtn}>
              {t("HM_HERO_CTA")} <Arrow />
            </button>
          </form>
          <p className={`${styles.privacy} ${styles.rise}`}>{t("PRIVACY")}</p>
          <ul className={`${styles.chips} ${styles.rise}`}>
            {LANDING_CHIPS.map((q) => (
              <li key={q}>
                <a href={workerHref(q)} lang={textLang(q)} dir="auto">
                  {q}
                </a>
              </li>
            ))}
          </ul>
        </div>
        <Phone />
      </div>
    </section>
  );
}

/** A phone drawn in CSS, showing a real answer from the tool, with icon bubbles on a dashed path. */
function Phone() {
  const { t } = useI18n();
  return (
    <div className={styles.phoneStage}>
      <svg className={styles.path} viewBox="0 0 400 480" aria-hidden="true" focusable="false">
        <path d="M30 420 C 0 300, 90 240, 60 150 S 160 10, 330 40" />
        <g className={styles.plane} transform="translate(332 22) rotate(18)">
          <path d="M0 14 L34 0 L22 30 L16 20 Z" />
          <path d="M16 20 L34 0" />
        </g>
      </svg>
      <span className={`${styles.bubble} ${styles.b1}`} aria-hidden="true"><IconSpeak /></span>
      <span className={`${styles.bubble} ${styles.b2}`} aria-hidden="true"><IconCode /></span>
      <span className={`${styles.bubble} ${styles.b3}`} aria-hidden="true"><IconBag /></span>
      <span className={`${styles.bubble} ${styles.b4}`} aria-hidden="true"><IconSlip /></span>
      <div className={styles.phone}>
        <div className={styles.notch} aria-hidden="true" />
        <div className={styles.screen}>
          <p className={styles.scrLabel}>{t("HM_MOCK_YOU")}</p>
          <p className={styles.scrQuery} lang="en">{MOCK_QUERY}</p>
          <div className={styles.scrCard}>
            <p className={styles.scrLabel}>{t("HM_MOCK_CODE")}</p>
            <p className={styles.scrCode} lang="en">{MOCK_CODE}</p>
            <p className={styles.scrTitle} lang="en">{MOCK_TITLE}</p>
            <p className={styles.scrLabel}>{t("HM_MOCK_FAMILY")}</p>
            <p className={styles.scrFamily} lang="en">{MOCK_FAMILY}</p>
          </div>
          <div className={styles.scrBars} aria-hidden="true">
            <span /><span /><span />
          </div>
        </div>
      </div>
    </div>
  );
}

/** FAQ art: a large green question mark between two simple figures, drawn in SVG. */
function FaqArt() {
  return (
    <svg className={styles.faqArt} viewBox="0 0 320 300" aria-hidden="true" focusable="false">
      <ellipse cx="160" cy="276" rx="140" ry="14" fill="#d3efdd" />
      <circle cx="160" cy="120" r="96" fill="#e6f6ec" />
      <text x="160" y="178" textAnchor="middle" fontSize="170" fontWeight="700" fill="#1a7f45" fontFamily="inherit">?</text>
      <g>
        <circle cx="58" cy="150" r="18" fill="#f2b48a" />
        <path d="M40 140 q18 -22 36 0 q-4 -16 -18 -16 q-14 0 -18 16z" fill="#2f2a45" />
        <path d="M28 272 v-70 q0 -28 30 -28 q30 0 30 28 v70z" fill="#f07b20" />
        <path d="M86 196 l26 -24" stroke="#f2b48a" strokeWidth="10" strokeLinecap="round" />
      </g>
      <g>
        <circle cx="262" cy="156" r="18" fill="#c98a63" />
        <path d="M244 150 q18 -26 36 0 v-6 q-18 -16 -36 0z" fill="#2f2a45" />
        <path d="M232 272 v-64 q0 -28 30 -28 q30 0 30 28 v64z" fill="#1a7f45" />
        <path d="M236 204 l-24 -20" stroke="#c98a63" strokeWidth="10" strokeLinecap="round" />
      </g>
    </svg>
  );
}

function measuredRate(p: Proportion | undefined): number | null {
  return p && typeof p.rate === "number" && p.n > 0 ? p.rate : null;
}

/** Results from /api/eval (E3, the system that ships), counted up as they scroll in. Nothing shows without a report. */
function Impact() {
  const { t } = useI18n();
  const [report, setReport] = useState<EvalReport | null>(null);

  useEffect(() => {
    let live = true;
    evalReport()
      .then((r) => live && setReport(r))
      .catch(() => live && setReport(null));
    return () => {
      live = false;
    };
  }, []);

  const e3 = report?.sets?.e3;
  const systems = e3 && e3.status === "run" ? e3.systems : null;
  const top5 = measuredRate(systems?.full?.hit5);
  const top1 = measuredRate(systems?.full?.hit1);
  const base = measuredRate(systems?.bm25?.hit5);
  const n = systems?.full?.hit5?.n ?? null;

  return (
    <section className={`${styles.section} ${styles.impact}`}>
      <div className={styles.wrap}>
        <header className={`${styles.head} ${styles.center}`} data-reveal="">
          <p className={styles.kick}>{t("HM_RESULTS_KICK")}</p>
          <h2 className={styles.title}>{t("LP_RESULTS_TITLE")}</h2>
        </header>
        {top5 !== null && top1 !== null && n !== null && (
          <div className={styles.statCards}>
            <div className={`${styles.statCard} ${styles.statA}`} data-reveal="">
              <CountUp to={Math.round(top5 * 100)} suffix="%" />
              <span>{t("LP_STAT_TOP5")}</span>
            </div>
            <div className={`${styles.statCard} ${styles.statB}`} data-reveal="">
              <CountUp to={Math.round(top1 * 100)} suffix="%" />
              <span>{t("LP_STAT_TOP1")}</span>
            </div>
            <div className={`${styles.statCard} ${styles.statC}`} data-reveal="">
              <CountUp to={n} suffix="" />
              <span>{t("HM_STAT_N")}</span>
            </div>
          </div>
        )}
        {base !== null && (
          <p className={styles.statFoot} data-reveal="">
            {t("LP_STAT_BASE")} <span lang="en">{Math.round(base * 100)}%</span>
          </p>
        )}
        <ul className={styles.promises}>
          {PROMISES.map((p) => (
            <li key={p.title} data-reveal="">
              <span className={styles.iconBox}>{p.icon}</span>
              <h3>{t(p.title)}</h3>
              <p>{t(p.body)}</p>
            </li>
          ))}
        </ul>
      </div>
      <div className={styles.marquee}>
        <p className={styles.marqueeLabel}>{t("HM_MARQUEE")}</p>
        <div className={styles.marqueeTrack}>
          {[0, 1].map((copy) => (
            <ul key={copy} className={styles.marqueeRow} aria-hidden={copy === 1 ? true : undefined}>
              {APP_CHIPS.map((q) => (
                <li key={q}>
                  <a href={workerHref(q)} lang={textLang(q)} dir="auto" tabIndex={copy === 1 ? -1 : undefined}>
                    {q}
                  </a>
                </li>
              ))}
            </ul>
          ))}
        </div>
      </div>
      <div className={styles.center}>
        <a className={styles.outlineBtn} href={README_URL} rel="noreferrer">
          {t("HM_REPORT")} <Arrow />
        </a>
      </div>
    </section>
  );
}

function CountUp({ to, suffix }: { to: number; suffix: string }) {
  const ref = useRef<HTMLSpanElement>(null);
  const [value, setValue] = useState(to);

  useEffect(() => {
    const node = ref.current;
    if (!node || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    setValue(0);
    let frame = 0;
    const seen = new IntersectionObserver((entries) => {
      if (!entries.some((e) => e.isIntersecting)) return;
      seen.disconnect();
      const start = performance.now();
      const tick = (now: number) => {
        const k = Math.min(1, (now - start) / 1400);
        setValue(Math.round(to * (1 - Math.pow(1 - k, 3))));
        if (k < 1) frame = requestAnimationFrame(tick);
      };
      frame = requestAnimationFrame(tick);
    });
    seen.observe(node);
    return () => {
      seen.disconnect();
      cancelAnimationFrame(frame);
    };
  }, [to]);

  return (
    <span ref={ref} className={styles.statNum} lang="en">
      {value}
      {suffix}
    </span>
  );
}

/* Icons: simple strokes, drawn here (no icon package). */
function Svg({ children }: { children: ReactNode }) {
  return (
    <svg viewBox="0 0 24 24" width="30" height="30" aria-hidden="true" focusable="false">
      {children}
    </svg>
  );
}
function IconSpeak() {
  return <Svg><path d="M4 5h16v10H9l-5 4z" /><path d="M8 9h8M8 12h5" /></Svg>;
}
function IconCode() {
  return <Svg><rect x="3" y="5" width="18" height="14" rx="2" /><path d="M7 10h4M7 14h10M14 10h3" /></Svg>;
}
function IconSlip() {
  return <Svg><path d="M6 3h9l4 4v14H6z" /><path d="M14 3v5h5M9 13h7M9 17h5" /></Svg>;
}
function IconBag() {
  return <Svg><rect x="3" y="7" width="18" height="13" rx="2" /><path d="M9 7V5h6v2M3 12h18" /></Svg>;
}
function IconShield() {
  return <Svg><path d="M12 3l8 3v6c0 4.5-3.4 8-8 9-4.6-1-8-4.5-8-9V6z" /><path d="M8.5 12l2.5 2.5 4.5-5" /></Svg>;
}
function IconPerson() {
  return <Svg><circle cx="12" cy="8" r="4" /><path d="M4 21c1.5-4 4.5-6 8-6s6.5 2 8 6" /></Svg>;
}
function IconDesk() {
  return <Svg><rect x="3" y="4" width="18" height="12" rx="2" /><path d="M8 20h8M12 16v4" /></Svg>;
}
function IconList() {
  return <Svg><path d="M9 6h11M9 12h11M9 18h11" /><circle cx="4.5" cy="6" r="1" /><circle cx="4.5" cy="12" r="1" /><circle cx="4.5" cy="18" r="1" /></Svg>;
}
function IconBook() {
  return <Svg><path d="M4 5c3-1 6-1 8 1 2-2 5-2 8-1v14c-3-1-6-1-8 1-2-2-5-2-8-1z" /><path d="M12 6v14" /></Svg>;
}
function IconSpark() {
  return <Svg><path d="M10 3l1.8 5.2L17 10l-5.2 1.8L10 17l-1.8-5.2L3 10l5.2-1.8zM18 14l.9 2.1L21 17l-2.1.9L18 20l-.9-2.1L15 17l2.1-.9z" /></Svg>;
}
function IconLock() {
  return <Svg><rect x="5" y="10" width="14" height="10" rx="2" /><path d="M8 10V7a4 4 0 0 1 8 0v3" /></Svg>;
}
function IconHeart() {
  return <Svg><path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z" /></Svg>;
}
function IconCheck() {
  return <Svg><circle cx="12" cy="12" r="9" /><path d="M8 12.5l2.7 2.7L16.5 9" /></Svg>;
}
function Sparkle({ className }: { className: string }) {
  return (
    <svg className={className} viewBox="0 0 48 48" aria-hidden="true" focusable="false">
      <path d="M18 4l3.5 11L32 18.5 21.5 22 18 33l-3.5-11L4 18.5 14.5 15zM38 28l1.8 5.2L45 35l-5.2 1.8L38 42l-1.8-5.2L31 35l5.2-1.8z" />
    </svg>
  );
}
