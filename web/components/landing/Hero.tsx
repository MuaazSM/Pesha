"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { LANDING_CHIPS } from "@/lib/examples";
import { searchHref } from "@/lib/links";
import { textLang, useI18n } from "@/lib/i18n";
import { Chips } from "../Chips";
import { ArrowIcon } from "../Icons";
import styles from "./Landing.module.css";

const MAX_CHARS = 500;

export function Hero() {
  const { t } = useI18n();
  const router = useRouter();
  const [text, setText] = useState("");

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    router.push(searchHref(text));
  }

  return (
    <section className={styles.hero}>
      <div className="container">
        <div className={styles.heroInner}>
          <p className={styles.eyebrow}>{t("LP_EYEBROW")}</p>
          <h1 id="hero-title" className={styles.display}>
            {t("LP_TITLE")}
          </h1>
          <p className={styles.lede}>{t("LP_SUB")}</p>
          <form className={styles.heroForm} onSubmit={onSubmit} role="search">
            <input
              type="text"
              className={styles.heroInput}
              aria-labelledby="hero-title"
              name="q"
              maxLength={MAX_CHARS}
              placeholder={t("PLACEHOLDER")}
              value={text}
              lang={textLang(text)}
              onChange={(e) => setText(e.target.value)}
              spellCheck={false}
              autoCorrect="off"
              autoCapitalize="off"
              autoComplete="off"
            />
            <button type="submit" className={styles.primary}>
              <span>{t("LP_CTA")}</span>
              <ArrowIcon />
            </button>
          </form>
          <p className={styles.privacy}>{t("PRIVACY")}</p>
          <Chips queries={LANDING_CHIPS} />
        </div>
      </div>
    </section>
  );
}
