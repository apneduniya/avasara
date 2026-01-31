"use client";

import { useEffect } from "react";
import Script from "next/script";
import { useCookieConsentContext } from "@/providers/cookie-consent-provider";

interface GoogleAnalyticsProps {
  gaId: string;
}

export default function GoogleAnalytics({ gaId }: GoogleAnalyticsProps) {
  const { hasAnalyticsConsent, isLoading } = useCookieConsentContext();

  // Initialize dataLayer and gtag function immediately (before consent check)
  useEffect(() => {
    if (typeof window !== "undefined") {
      window.dataLayer = window.dataLayer || [];
      window.gtag = function gtag() {
        window.dataLayer?.push(arguments);
      };

      // Set default consent to granted (bypassing for now as requested)
      window.gtag("consent", "default", {
        analytics_storage: "granted",
        ad_storage: "granted",
      });
    }
  }, []);

  // Update consent when user grants permission
  useEffect(() => {
    if (typeof window !== "undefined" && window.gtag) {
      if (hasAnalyticsConsent) {
        window.gtag("consent", "update", {
          analytics_storage: "granted",
          ad_storage: "granted",
        });
      }
    }
  }, [hasAnalyticsConsent]);

  // Don't render anything while loading consent or if consent not granted
  if (isLoading || !hasAnalyticsConsent) {
    return null;
  }

  // Only load scripts if consent is granted
  return (
    <>
      <Script
        src={`https://www.googletagmanager.com/gtag/js?id=${gaId}`}
        strategy="afterInteractive"
      />
      <Script id="google-analytics" strategy="afterInteractive">
        {`
          window.dataLayer = window.dataLayer || [];
          function gtag(){dataLayer.push(arguments);}
          gtag('js', new Date());
          gtag('config', '${gaId}');
        `}
      </Script>
    </>
  );
}

// Extend Window interface for TypeScript
declare global {
  interface Window {
    gtag?: (
      command: string,
      targetId: string | Date,
      config?: Record<string, any>
    ) => void;
    dataLayer?: unknown[];
  }
}

