// GET /api/browse (same origin). Items are the list as published: code, official title, number of children.
export interface BrowseItem {
  code: string;
  title: string;
  n: number;
  /** Only on occupation items. */
  has_description?: boolean;
}

export interface BrowseTrailStep {
  code: string;
  title: string;
}

export interface BrowseResponse {
  level: "division" | "family" | "occupation";
  trail: BrowseTrailStep[];
  items: BrowseItem[];
}

/** The level asked for: a family wins over a division; empty values count as absent. */
export async function fetchBrowse(division: string | null, family: string | null, signal?: AbortSignal): Promise<BrowseResponse> {
  const params = new URLSearchParams();
  if (family) params.set("family", family);
  else if (division) params.set("division", division);
  const query = params.toString();
  const response = await fetch(`/api/browse${query ? `?${query}` : ""}`, { credentials: "same-origin", cache: "no-store", signal });
  if (!response.ok) throw new Error(`browse ${response.status}`);
  return (await response.json()) as BrowseResponse;
}
