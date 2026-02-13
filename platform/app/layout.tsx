import type { Metadata } from "next";
import "./globals.css";
import { Suspense } from "react";

import { fontClassName } from "@/components/fonts";
import { constructMetaData, constructViewport } from "@/utils/create-metadata";
import Providers from "@/providers";
import { Toaster } from "@/components/ui/sonner";
import { PostHogPageView } from "@/lib/posthog";
import GoogleAnalytics from "@/components/analytics/google-analytics";
import ConditionalVercelAnalytics from "@/components/analytics/vercel-analytics";
import CookieConsent from "@/components/common/cookie-consent";

export const metadata: Metadata = constructMetaData({
  url: "/",
});

export const viewport = constructViewport();

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  const gaId = process.env.NEXT_PUBLIC_GA_ID || "G-BYRYQ8Q52L";

  return (
    <html lang="en" suppressHydrationWarning>
      <body className={fontClassName}>
        <Providers>
          {gaId && <GoogleAnalytics gaId={gaId} />}
          <Suspense fallback={null}>
            <PostHogPageView />
          </Suspense>
          {children}
          <Toaster />
          <CookieConsent />
          <ConditionalVercelAnalytics />
        </Providers>
      </body>
    </html>
  );
}
