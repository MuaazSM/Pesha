"use client";

import { useSearchParams } from "next/navigation";
import { BrowseClient } from "./BrowseClient";

/** Reads ?division= and ?family= from the URL. Rendered inside <Suspense> so the static export works. */
export function BrowseParams() {
  const params = useSearchParams();
  return <BrowseClient division={params.get("division")} family={params.get("family")} />;
}
