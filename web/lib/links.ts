// The only external links the site may carry (checked by scripts/check-build.mjs and scripts/audit.py):
// the repository, its README, job posts on the National Career Service portal, and official government pages
// (.gov.in, .nic.in, maandhan.in) for schemes and apprenticeships.
export const SOURCE_URL = "https://github.com/MuaazSM/Pesha";
export const README_URL = "https://github.com/MuaazSM/Pesha#readme";
export const NCS_JOBS_URL = "https://ncs.gov.in/job-listing";
export const APPRENTICESHIP_URL = "https://www.apprenticeshipindia.gov.in/apprenticeship/opportunity";

/** Link into the app. Always carries `q`, even when empty, so an empty search shows MSG_EMPTY. */
export function searchHref(q: string, compare = false): string {
  const params = new URLSearchParams({ q });
  if (compare) params.set("compare", "1");
  return `/search/?${params.toString()}`;
}
