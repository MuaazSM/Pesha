import { splitCode } from "@/lib/script";
import styles from "./Code.module.css";

/** The 4-digit family code. */
export function FamilyCode({ code }: { code: string }) {
  return <span className={styles.family}>{code}</span>;
}

/** The 8-digit occupation code, "7531.0100", with the suffix muted. */
export function OccupationCode({ code }: { code: string }) {
  const [head, tail] = splitCode(code);
  return (
    <span className={styles.occupation}>
      {head}
      <span className={styles.tail}>{tail}</span>
    </span>
  );
}
