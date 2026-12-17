// Which ?code= values the slip looks up. Pure functions, no imports, so scripts/units.test.mjs can test them.

/** Every NCO-2015 occupation code in the index is four digits, a dot, four digits (e.g. 7531.0100). */
const OCCUPATION_CODE = /^\d{4}\.\d{4}$/;

/** The ?code= value as a link may carry it: spaces around it, or a full stop or comma a chat app glued on the end.
 *  Only those are removed; anything else is left for isOccupationCode to reject. */
export function slipCode(raw: string | null): string | null {
  if (raw === null) return null;
  return raw.trim().replace(/[.,;)]+$/, "");
}

/** True when `code` has the shape of an occupation code and is worth asking the API about. */
export function isOccupationCode(code: string | null): code is string {
  return code !== null && OCCUPATION_CODE.test(code);
}

/** True when a failed lookup means "no such occupation" (the API's 404), not a network or server problem. */
export function isNotFound(status: number | undefined): boolean {
  return status === 404;
}
