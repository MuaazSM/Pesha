"use client";

import { useEffect, useId, useState, type CSSProperties } from "react";
import { occupation as fetchOccupation, related as fetchRelated } from "@/lib/api";
import { useI18n } from "@/lib/i18n";
import type { FamilyResult, RelatedFamily } from "@/lib/types";
import { FamilyCode } from "./Code";
import { EshramBand } from "./EshramBand";
import { Apprenticeships } from "./Apprenticeships";
import { Jobs } from "./Jobs";
import { Schemes } from "./Schemes";
import { CheckIcon, ChevronIcon } from "./Icons";
import { OccupationRow, RelatedList } from "./OccupationRow";
import styles from "./FamilyCard.module.css";

interface Props {
  result: FamilyResult;
  order: number;
  /** One line per family (compare columns, landing): no expand, no occupation rows. */
  compact?: boolean;
  /** The search was confident (state "ok"): the first card is marked and opens by itself. */
  confident?: boolean;
}

const EVIDENCE_LABELS = {
  title: "EV_TITLE",
  desc: "EV_DESC",
  family: "EV_FAMILY",
  hi: "EV_HI",
  keyword: "EV_KEYWORD",
} as const;

interface FamilyExtras {
  description: string;
  related: RelatedFamily[];
}

/** The family description (carried on any of its occupation records) and related families. Failures show nothing. */
async function loadExtras(result: FamilyResult): Promise<FamilyExtras> {
  const first = result.occupations[0];
  const [description, related] = await Promise.all([
    first
      ? fetchOccupation(first.code)
          .then((record) => record.family_description ?? "")
          .catch(() => "")
      : Promise.resolve(""),
    fetchRelated(result.family_code)
      .then((response) => response.related)
      .catch(() => [] as RelatedFamily[]),
  ]);
  return { description, related };
}

/** A 4-digit family: rank, code, title, division, which text matched; expands to its occupations. */
export function FamilyCard({ result, order, compact = false, confident = false }: Props) {
  const { t } = useI18n();
  const bodyId = useId();
  const best = confident && order === 0;
  const [open, setOpen] = useState(best && !compact);
  const [extras, setExtras] = useState<FamilyExtras | null>(null);
  const { evidence } = result;
  const style = { "--i": Math.min(order, 4) } as CSSProperties;

  useEffect(() => {
    if (!open || extras || compact) return;
    let live = true;
    void loadExtras(result).then((loaded) => {
      if (live) setExtras(loaded);
    });
    return () => {
      live = false;
    };
  }, [open, extras, compact, result]);

  const rank = (
    <span className={`${styles.rank} ${best ? styles.rankBest : ""}`} aria-hidden="true">
      {result.rank}
    </span>
  );
  const evidenceLine = (
    <p className={styles.evidence}>
      <CheckIcon size={18} className={styles.evidenceIcon} />
      <span>{t(EVIDENCE_LABELS[evidence.view])}</span>
    </p>
  );
  const division = (
    <p className={styles.division} lang="en">
      ({result.division_title})
    </p>
  );

  if (compact) {
    return (
      <li className={`${styles.compactRow} ${styles.settle}`} style={style}>
        {rank}
        <div className={styles.compactBody}>
          <FamilyCode code={result.family_code} />
          <h3 className={`${styles.title} ${styles.titleCompact}`} lang="en">
            {result.family_title}
          </h3>
          {division}
          {evidenceLine}
        </div>
      </li>
    );
  }

  return (
    <li className={`${styles.card} ${best ? styles.best : ""} ${styles.settle}`} style={style}>
      <div className={styles.head}>
        {rank}
        <span className={`${styles.code} ${best ? styles.codeLarge : ""}`}>
          <FamilyCode code={result.family_code} />
        </span>
        <div className={styles.divisionArea}>{division}</div>
        <h3 className={`${styles.title} ${best ? styles.titleBest : ""}`} lang="en">
          {result.family_title}
        </h3>
        <div className={styles.evidenceArea}>
          {evidenceLine}
          {evidence.text && (
            <p className={styles.evidenceText} lang={evidence.view === "hi" ? "hi" : "en"}>
              {evidence.text}
            </p>
          )}
        </div>
        <button
          type="button"
          className={`${styles.expand} ${open ? styles.expandOpen : ""}`}
          aria-expanded={open}
          aria-controls={bodyId}
          aria-label={result.family_title}
          onClick={() => setOpen((value) => !value)}
        >
          <ChevronIcon />
        </button>
      </div>

      <EshramBand codes={result.eshram_codes} className={open ? "" : styles.bandLast} />

      <div id={bodyId} className={styles.body} hidden={!open}>
        {extras?.description && (
          <div className={styles.block}>
            <p className={styles.description} lang="en">
              {extras.description}
            </p>
          </div>
        )}
        {result.occupations.length > 0 && (
          <div className={`${styles.block} ${styles.occupations}`}>
            <ul className={styles.occupationList}>
              {result.occupations.map((hit, index) => (
                <OccupationRow key={hit.code} hit={hit} showRelated={false} primary={best && index === 0} />
              ))}
            </ul>
          </div>
        )}
        {open && (
          <div className={styles.block}>
            <Schemes familyCode={result.family_code} />
            <Jobs familyCode={result.family_code} />
            <Apprenticeships familyCode={result.family_code} />
          </div>
        )}
        {extras && extras.related.length > 0 && (
          <div className={styles.block}>
            <RelatedList families={extras.related} />
          </div>
        )}
        <div className={styles.footer}>
          <p className={styles.source}>{t("SRC_LINE")}</p>
        </div>
      </div>
    </li>
  );
}
