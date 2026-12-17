// Which ?code= values the slip looks up. Pure functions, no imports, so scripts/units.test.mjs can test them.

/** Every NCO-2015 occupation code in the index is four digits, a dot, four digits (e.g. 7531.0100). */
const OCCUPATION_CODE = /^\d{4}\.\d{4}$/;

/** True when `code` has the shape of an occupation code and is worth asking the API about. */
export function isOccupationCode(code: string | null): code is string {
  return code !== null && OCCUPATION_CODE.test(code);
}

/** True when a failed lookup means "no such occupation" (the API's 404), not a network or server problem. */
export function isNotFound(status: number | undefined): boolean {
  return status === 404;
}
