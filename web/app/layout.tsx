import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import { LangProvider } from "@/lib/i18n";
import { t } from "@/lib/strings";
import { plexDevanagari, plexMono, plexSans, plexSerif } from "./fonts";
import "@/styles/tokens.css";
import "@/styles/base.css";

export const metadata: Metadata = {
  title: t("APP_NAME"),
  description: t("TAGLINE"),
  other: { google: "notranslate", "mobile-web-app-capable": "yes" },
  manifest: "/manifest.webmanifest",
  icons: { icon: "/icons/icon-192.png", apple: "/icons/apple-touch-icon.png" },
  appleWebApp: { capable: true, title: "Pesha", statusBarStyle: "default" },
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#FFFFFF",
};

const fontVars = [plexSans.variable, plexDevanagari.variable, plexSerif.variable, plexMono.variable].join(" ");

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" translate="no" className={fontVars}>
      <body>
        <LangProvider>{children}</LangProvider>
      </body>
    </html>
  );
}
