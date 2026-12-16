import { BatchTeaser } from "@/components/landing/BatchTeaser";
import { EvalResults } from "@/components/landing/EvalResults";
import { Hero } from "@/components/landing/Hero";
import { HowItWorks } from "@/components/landing/HowItWorks";
import { Languages } from "@/components/landing/Languages";
import { LiveCompare } from "@/components/landing/LiveCompare";
import { OneModel } from "@/components/landing/OneModel";
import { SiteFooter } from "@/components/SiteFooter";
import { SiteHeader } from "@/components/SiteHeader";

export default function LandingPage() {
  return (
    <>
      <SiteHeader />
      <main>
        <Hero />
        <LiveCompare />
        <Languages />
        <BatchTeaser />
        <HowItWorks />
        <EvalResults />
        <OneModel />
      </main>
      <SiteFooter full />
    </>
  );
}
