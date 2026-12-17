import { SiteFooter } from "@/components/SiteFooter";
import { SiteHeader } from "@/components/SiteHeader";
import { WorkerClient } from "./WorkerClient";

export default function WorkerPage() {
  return (
    <>
      <SiteHeader />
      <WorkerClient />
      <SiteFooter />
    </>
  );
}
