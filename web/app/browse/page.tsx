import { Suspense } from "react";
import { SiteFooter } from "@/components/SiteFooter";
import { SiteHeader } from "@/components/SiteHeader";
import { BrowseClient } from "./BrowseClient";
import { BrowseParams } from "./BrowseParams";

export default function BrowsePage() {
  return (
    <>
      <SiteHeader />
      <Suspense fallback={<BrowseClient division={null} family={null} />}>
        <BrowseParams />
      </Suspense>
      <SiteFooter />
    </>
  );
}
