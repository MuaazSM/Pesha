import { splitCode } from "@/lib/script";
import styles from "./Code.module.css";

export type CodeSize = "sm" | "md" | "lg";

const SIZE: Record<CodeSize, string> = { sm: styles.sm, md: "", lg: styles.lg };

/** The 4-digit family code: a solid ink block. */
export function FamilyCode({ code, size = "md" }: { code: string; size?: CodeSize }) {
  return <span className={`${styles.family} ${SIZE[size]}`}>{code}</span>;
}

/** The 8-digit occupation code, "7531.0100": an outline, family digits bold, the suffix muted. */
export function OccupationCode({ code, size = "md" }: { code: string; size?: CodeSize }) {
  const [head, tail] = splitCode(code);
  return (
    <span className={`${styles.occupation} ${SIZE[size]}`}>
      <span className={styles.head}>{head}</span>
      <span className={styles.tail}>{tail}</span>
    </span>
  );
}

/** A code not yet known: dashed, never a real-looking number. `mask` is the visible placeholder, e.g. "····". */
export function UnknownCode({ mask = "····" }: { mask?: string }) {
  return (
    <span className={styles.unknown} aria-hidden="true">
      {mask}
    </span>
  );
}
