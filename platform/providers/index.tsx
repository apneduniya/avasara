"use client";

import { useEffect, useState } from "react";
import { QueryClientProvider } from "@tanstack/react-query";
import { queryClient } from "@/lib/query-client";
import { ReactQueryDevtools } from "@tanstack/react-query-devtools";
import posthog, { PostHog } from "posthog-js";
import { PostHogProvider, PostHog as PostHogReact } from "@posthog/react";
import { CookieConsentProvider, useCookieConsentContext } from "./cookie-consent-provider";
import { hasAnalyticsConsent } from "@/lib/cookie-consent";
import LocationSyncProvider from "@/components/providers/location-sync-provider";

function PostHogWrapper({ children }: { children: React.ReactNode }) {
  const [posthogClient, setPosthogClient] = useState<PostHogReact | null>(null);
  const { hasAnalyticsConsent: consentGranted } = useCookieConsentContext();

  useEffect(() => {
    // Skip PostHog initialization in development
    if (process.env.NODE_ENV === "development") {
      return;
    }

    // Only initialize if consent is granted
    if (!consentGranted) {
      return;
    }

    if (typeof window !== "undefined") {
      const posthogKey = process.env.NEXT_PUBLIC_POSTHOG_KEY;
      // Use reverse proxy to bypass ad blockers
      if (posthogKey) {
        posthog.init(posthogKey, {
          api_host: '/ph',
          ui_host: 'https://us.posthog.com',        
          person_profiles: "identified_only",
          capture_pageview: false,
          capture_pageleave: true,
          loaded: (posthog) => {
            setPosthogClient(posthog as PostHogReact);
          },
        });
      }
    }
  }, [consentGranted]);

  const isProduction = process.env.NODE_ENV === "production";
  const content = (
    <QueryClientProvider client={queryClient}>
      <LocationSyncProvider />
      {children}
      {/* <ReactQueryDevtools initialIsOpen={false} /> */}
    </QueryClientProvider>
  );

  if (isProduction && consentGranted && (posthogClient || posthog)) {
    return (
      <PostHogProvider client={posthogClient || posthog}>
        {content}
      </PostHogProvider>
    );
  }

  return content;
}

export default function Providers({ children }: { children: React.ReactNode }) {
  return (
    <CookieConsentProvider>
      <PostHogWrapper>{children}</PostHogWrapper>
    </CookieConsentProvider>
  );
}
