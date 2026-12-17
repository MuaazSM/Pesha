"use client";

import { useRouter } from "next/navigation";
import { useEffect, useRef, useState, type CSSProperties, type FormEvent, type ReactNode } from "react";
import { evalReport } from "@/lib/api";
import { APP_CHIPS, LANDING_CHIPS } from "@/lib/examples";
import { README_URL, searchHref } from "@/lib/links";
import { textLang, useI18n } from "@/lib/i18n";
import type { StringKey } from "@/lib/strings";
import type { EvalReport, Proportion } from "@/lib/types";
import { LangToggle } from "../LangToggle";
import styles from "./Home.module.css";

const MAX_CHARS = 500;

const NAV: { href: string; label: StringKey }[] = [
  { href: "/me/", label: "NAV_WORKER" },
  { href: "/search/", label: "NAV_SEARCH" },
  { href: "/batch/", label: "NAV_BATCH" },
  { href: "/browse/", label: "NAV_BROWSE" },
];

const GETS: { title: StringKey; body: StringKey; icon: ReactNode }[] = [
  { title: "HM_G1_T", body: "HM_G1_B", icon: <IconSpeak /> },
  { title: "HM_G2_T", body: "HM_G2_B", icon: <IconCode /> },
  { title: "HM_G3_T", body: "HM_G3_B", icon: <IconSlip /> },
  { title: "HM_G4_T", body: "HM_G4_B", icon: <IconBag /> },
  { title: "HM_G5_T", body: "HM_G5_B", icon: <IconShield /> },
];

const STEPS: { letter: string; word: StringKey; line: StringKey }[] = [
  { letter: "K", word: "HM_FW_K_W", line: "HM_FW_K_L" },
  { letter: "A", word: "HM_FW_A1_W", line: "HM_FW_A1_L" },
  { letter: "A", word: "HM_FW_A2_W", line: "HM_FW_A2_L" },
  { letter: "M", word: "HM_FW_M_W", line: "HM_FW_M_L" },
];

const DOORS: { title: StringKey; body: StringKey; link: StringKey; href: string; icon: ReactNode }[] = [
  { title: "HM_D1_T", body: "HM_D1_B", link: "HM_CTA", href: "/me/", icon: <IconPerson /> },
  { title: "HM_D2_T", body: "HM_D2_B", link: "HM_D2_L", href: "/search/", icon: <IconDesk /> },
  { title: "HM_D3_T", body: "HM_D3_B", link: "HM_D3_L", href: "/batch/", icon: <IconList /> },
  { title: "HM_D4_T", body: "HM_D4_B", link: "HM_D4_L", href: "/browse/", icon: <IconBook /> },
];

const PROMISES: { title: StringKey; body: StringKey; icon: ReactNode }[] = [
  { title: "HM_P1_T", body: "HM_P1_B", icon: <IconSpark /> },
  { title: "HM_P2_T", body: "HM_P2_B", icon: <IconBook /> },
  { title: "HM_P3_T", body: "HM_P3_B", icon: <IconSpeak /> },
  { title: "HM_P4_T", body: "HM_P4_B", icon: <IconLock /> },
  { title: "HM_P5_T", body: "HM_P5_B", icon: <IconHeart /> },
  { title: "HM_P6_T", body: "HM_P6_B", icon: <IconCheck /> },
];

const VISION: { title: StringKey; body: StringKey }[] = [
  { title: "HM_V1_T", body: "HM_V1_B" },
  { title: "HM_V2_T", body: "HM_V2_B" },
  { title: "HM_V3_T", body: "HM_V3_B" },
];

function workerHref(q: string): string {
  return `/me/?q=${encodeURIComponent(q.trim())}`;
}

/** The landing page: a dark hero with moving light, what a worker gets, the K.A.A.M. steps, one card per kind of
 *  user, measured results from /api/eval, and the aim. Motion is CSS; scripts only mark elements as they scroll in. */
export function Home() {
  const { t } = useI18n();
  const root = useRef<HTMLDivElement>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    const node = root.current;
    if (!node) return;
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
      { rootMargin: "0px 0px -12% 0px" },
    );
    const watch = () => node.querySelectorAll("[data-reveal]:not([data-in])").forEach((el) => reveal.observe(el));
    watch();
    // Results arrive after /api/eval answers; watch the cards it adds too.
    const added = new MutationObserver(watch);
    added.observe(node, { childList: true, subtree: true });

    const beams = Array.from(node.querySelectorAll<HTMLElement>("[data-progress]"));
    let frame = 0;
    const onScroll = () => {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(() => {
        const vh = window.innerHeight;
        for (const el of beams) {
          const box = el.getBoundingClientRect();
          const p = Math.min(1, Math.max(0, (vh - box.top) / (box.height + vh)));
          el.style.setProperty("--p", p.toFixed(3));
        }
      });
    };
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => {
      reveal.disconnect();
      added.disconnect();
      window.removeEventListener("scroll", onScroll);
      cancelAnimationFrame(frame);
    };
  }, []);

  return (
    <div ref={root} className={`${styles.page} ${ready ? styles.ready : ""}`}>
      <div className={styles.guides} aria-hidden="true" />
      <Header />
      <main>
        <Hero />

        <section className={styles.approach} data-progress="">
          <div className={styles.beam} aria-hidden="true" />
          <div className={styles.wrap}>
            <div className={styles.approachGrid}>
              <h2 className={styles.stickyTitle}>
                <span className={styles.light}>{t("HM_GET_A")}</span> <strong>{t("HM_GET_B")}</strong>
              </h2>
              <ul className={styles.getList}>
                {GETS.map((g) => (
                  <li key={g.title} className={styles.getItem} data-reveal="">
                    <span className={styles.iconBox}>{g.icon}</span>
                    <h3>{t(g.title)}</h3>
                    <p>{t(g.body)}</p>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </section>

        <div className={styles.bloom} aria-hidden="true" />

        <section className={styles.framework}>
          <div className={styles.wrap}>
            <h2 className={styles.fwTitle} data-reveal="">
              <Sparkle className={styles.sparkL} />
              {t("HM_FW_A")} <span className={styles.accent}>{t("HM_FW_B")}</span>
              <Sparkle className={styles.sparkR} />
            </h2>
            <div className={styles.orbitStage} data-reveal="">
              {STEPS.map((s, i) => (
                <p key={s.word} className={`${styles.step} ${styles[`step${i}`]}`}>
                  <span className={styles.stepWord}>
                    <b>{t(s.word).slice(0, 1)}</b>
                    {t(s.word).slice(1)}
                  </span>
                  <span className={styles.stepLine}>{t(s.line)}</span>
                </p>
              ))}
              <div className={styles.orbit} aria-hidden="true">
                <div className={styles.orbitRing} />
                <div className={styles.globe}>
                  <div className={styles.globeGrid} />
                  <div className={styles.letters}>
                    {STEPS.map((s, i) => (
                      <span key={i}>{s.letter}</span>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        <section className={styles.doors} id="orgs">
          <div className={styles.wrap}>
            <header className={styles.doorsHead}>
              <h2>{t("HM_DOORS_TITLE")}</h2>
              <p>{t("HM_DOORS_SUB")}</p>
            </header>
            <ol className={styles.stack}>
              {DOORS.map((d, i) => (
                <li key={d.title} className={styles.stackCard} style={{ ["--i" as string]: i } as CSSProperties}>
                  <span className={styles.iconBox}>{d.icon}</span>
                  <h3>{t(d.title)}</h3>
                  <p>{t(d.body)}</p>
                  <a className={styles.cardLink} href={d.href}>
                    {t(d.link)} <span aria-hidden="true">→</span>
                  </a>
                </li>
              ))}
            </ol>
          </div>
        </section>

        <Impact />

        <section className={styles.vision}>
          <div className={styles.wrap}>
            <p className={styles.visionKick} data-reveal="">
              {t("HM_VISION_KICK")}
            </p>
            <h2 className={styles.visionTitle} data-reveal="">
              {t("HM_VISION_A")} <span className={styles.soft}>{t("HM_VISION_B")}</span>
            </h2>
            <p className={styles.visionSub} data-reveal="">
              {t("HM_VISION_SUB")}
            </p>
            <div className={styles.visionCards}>
              {VISION.map((v) => (
                <div key={v.title} className={styles.visionCard} data-reveal="">
                  <h3>{t(v.title)}</h3>
                  <p>{t(v.body)}</p>
                </div>
              ))}
            </div>
            <a className={`${styles.pillBtn} ${styles.pillLight}`} href="/me/" data-reveal="">
              {t("HM_CTA")} <span aria-hidden="true">→</span>
            </a>
          </div>
        </section>
      </main>
    </div>
  );
}

function Header() {
  const { t } = useI18n();
  const [open, setOpen] = useState(false);
  return (
    <header className={styles.header}>
      <div className={`${styles.wrap} ${styles.headerInner}`}>
        <a className={styles.brand} href="/">
          <span className={styles.brandDeva} lang="hi">
            पेशा
          </span>
          <span className={styles.brandLatn} lang="en">
            Pesha
          </span>
        </a>
        <button
          type="button"
          className={styles.menuBtn}
          aria-expanded={open}
          aria-controls="home-nav"
          onClick={() => setOpen((v) => !v)}
        >
          <span className={styles.menuBars} aria-hidden="true" />
          {t("HM_MENU")}
        </button>
        <nav id="home-nav" className={`${styles.nav} ${open ? styles.navOpen : ""}`} onClick={() => setOpen(false)}>
          {NAV.map((n) => (
            <a key={n.href} className={styles.navPill} href={n.href}>
              {t(n.label)}
            </a>
          ))}
          <a className={styles.navPill} href="#orgs">
            {t("HM_NAV_ORGS")}
          </a>
        </nav>
        <div className={styles.lang}>
          <LangToggle />
        </div>
      </div>
    </header>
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
      <div className={styles.streaks} aria-hidden="true">
        {Array.from({ length: 9 }, (_, i) => (
          <span key={i} className={styles.streak} />
        ))}
      </div>
      <div className={`${styles.wrap} ${styles.heroInner}`}>
        <p className={`${styles.kicker} ${styles.rise}`}>{t("HM_KICKER")}</p>
        <h1 className={`${styles.heroTitle} ${styles.rise}`}>
          {t("HM_TITLE_A")} <span className={styles.glow}>{t("HM_TITLE_B")}</span>
        </h1>
        <p className={`${styles.heroSub} ${styles.rise}`}>{t("HM_SUB")}</p>
        <form className={`${styles.heroForm} ${styles.rise}`} onSubmit={onSubmit} role="search">
          <label htmlFor="hero-q" className={styles.srOnly}>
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
          <button type="submit" className={styles.heroBtn}>
            {t("HM_CTA")}
          </button>
        </form>
        <p className={`${styles.privacy} ${styles.rise}`}>{t("PRIVACY")}</p>
        <ul className={`${styles.heroChips} ${styles.rise}`}>
          {LANDING_CHIPS.map((q) => (
            <li key={q}>
              <a href={workerHref(q)} lang={textLang(q)} dir="auto">
                {q}
              </a>
            </li>
          ))}
        </ul>
        <div className={`${styles.heroActions} ${styles.rise}`}>
          <a className={styles.pillBtn} href="#orgs">
            {t("HM_NAV_ORGS")}
          </a>
          <a className={`${styles.pillBtn} ${styles.pillLight}`} href={README_URL} rel="noreferrer">
            {t("LNK_README")}
          </a>
        </div>
      </div>
    </section>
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
    <section className={styles.impact}>
      <div className={styles.wrap}>
        <h2 className={styles.impactTitle} data-reveal="">
          {t("LP_RESULTS_TITLE")}
        </h2>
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
        <a className={`${styles.pillBtn} ${styles.pillLight}`} href={README_URL} rel="noreferrer">
          {t("HM_REPORT")}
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
