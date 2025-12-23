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
            if (process.env.NODE_ENV === "development") {
              console.log("✅ PostHog initialized successfully");
            }
            setPosthogClient(posthog);
          },
        });
      } else {
        if (process.env.NODE_ENV === "development") {
          console.warn("⚠️ PostHog key not found. Set NEXT_PUBLIC_POSTHOG_KEY in your .env file");
        }
      }
    }
  }, []);

  return (
    <PostHogProvider client={posthogClient || posthog}>
      <QueryClientProvider client={queryClient}>
        {children}
        {/* <ReactQueryDevtools initialIsOpen={false} /> */}
      </QueryClientProvider>
    </PostHogProvider>
  );
}
