"use client";

import { useEffect } from "react";
import { usePathname, useSearchParams } from "next/navigation";
import { safeCapture } from "./posthog-utils";
import { useCookieConsentContext } from "@/providers/cookie-consent-provider";

export function PostHogPageView() {
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const { hasAnalyticsConsent } = useCookieConsentContext();

  useEffect(() => {
    // Only track if consent is granted
    if (!hasAnalyticsConsent) {
      return;
    }

    if (pathname) {
      let url = window.origin + pathname;
      if (searchParams && searchParams.toString()) {
        url = url + `?${searchParams.toString()}`;
      }
      safeCapture("$pageview", {
        $current_url: url,
      });
    }
  }, [pathname, searchParams, hasAnalyticsConsent]);

  return null;
}

