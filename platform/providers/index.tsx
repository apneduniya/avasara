"use client";

import { useEffect, useState } from "react";
import { QueryClientProvider } from "@tanstack/react-query";
import { queryClient } from "@/lib/query-client";
import { ReactQueryDevtools } from "@tanstack/react-query-devtools";
import posthog from "posthog-js";
import { PostHogProvider } from "@posthog/react";


export default function Providers({ children }: { children: React.ReactNode }) {
  const [posthogClient, setPosthogClient] = useState<typeof posthog | null>(null);

  useEffect(() => {
    // Skip PostHog initialization in development
    if (process.env.NODE_ENV === "development") {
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
            setPosthogClient(posthog);
          },
        });
      }
    }
  }, []);

  const isProduction = process.env.NODE_ENV === "production";
  const content = (
    <QueryClientProvider client={queryClient}>
      {children}
      {/* <ReactQueryDevtools initialIsOpen={false} /> */}
    </QueryClientProvider>
  );

  if (isProduction && (posthogClient || posthog)) {
    return (
      <PostHogProvider client={posthogClient || posthog}>
        {content}
      </PostHogProvider>
    );
  }

  return content;
}
