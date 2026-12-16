import { Suspense } from "react";
import { SiteFooter } from "@/components/SiteFooter";
import { SiteHeader } from "@/components/SiteHeader";
import { SlipClient } from "./SlipClient";
import "@/styles/print.css";

export default function SlipPage() {
  return (
    <div className="slip-page">
      <SiteHeader />
      <Suspense fallback={null}>
        <SlipClient />
      </Suspense>
      <SiteFooter />
    </div>
  );
}
