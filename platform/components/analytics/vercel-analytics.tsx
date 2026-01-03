"use client";

import { Analytics } from "@vercel/analytics/next";
import { useCookieConsentContext } from "@/providers/cookie-consent-provider";

export default function ConditionalVercelAnalytics() {
  const { hasAnalyticsConsent } = useCookieConsentContext();

  // Only render if consent is granted
  if (!hasAnalyticsConsent) {
    return null;
  }

  return <Analytics />;
}

