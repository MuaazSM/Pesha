import { SiteFooter } from "@/components/SiteFooter";
import { SiteHeader } from "@/components/SiteHeader";
import { BatchClient } from "./BatchClient";

export default function BatchPage() {
  return (
    <>
      <SiteHeader />
      <BatchClient />
      <SiteFooter />
    </>
  );
}
