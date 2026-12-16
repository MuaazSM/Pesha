// The only two external links the site may carry (checked by scripts/check-build.mjs).
export const SOURCE_URL = "https://github.com/MuaazSM/Pesha";
export const README_URL = "https://github.com/MuaazSM/Pesha#readme";

/** Link into the app. Always carries `q`, even when empty, so an empty search shows MSG_EMPTY. */
export function searchHref(q: string, compare = false): string {
  const params = new URLSearchParams({ q });
  if (compare) params.set("compare", "1");
  return `/search/?${params.toString()}`;
}
