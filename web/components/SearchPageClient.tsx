"use client";

import { useSearchParams } from "next/navigation";
import { SearchApp } from "./SearchApp";

/** Reads ?q= and ?compare=1 from the URL. Rendered inside <Suspense> so the static export works. */
export function SearchPageClient() {
  const params = useSearchParams();
  return <SearchApp q={params.get("q")} compare={params.get("compare") === "1"} />;
}
