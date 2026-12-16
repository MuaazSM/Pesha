import { Suspense } from "react";
import { SearchApp } from "@/components/SearchApp";
import { SearchPageClient } from "@/components/SearchPageClient";
import { SiteFooter } from "@/components/SiteFooter";
import { SiteHeader } from "@/components/SiteHeader";

export default function SearchPage() {
  return (
    <>
      <SiteHeader />
      <Suspense fallback={<SearchApp q={null} compare={false} />}>
        <SearchPageClient />
      </Suspense>
      <SiteFooter />
    </>
  );
}
