"use client";

import { useEffect } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { useAuth } from "@/hooks/use-auth";
import posthog from "posthog-js";
import StatusSection from "@/components/sections/status";

interface OpportunityRedirectClientProps {
  opportunity: {
    id: number;
    title: string;
    know_more_link: string;
  };
  telegramUsername?: string | null;
}

export default function OpportunityRedirectClient({
  opportunity,
  telegramUsername,
}: OpportunityRedirectClientProps) {
  const router = useRouter();
  const { user } = useAuth();

  useEffect(() => {
    // Track view event in PostHog
    if (user?.id) {
      try {
        posthog.capture("opportunity_viewed", {
          opportunity_id: opportunity.id,
          opportunity_title: opportunity.title,
          source: telegramUsername ? "telegram" : "web",
        });
      } catch (e) {
        console.warn("Failed to track PostHog event:", e);
      }
    }

    // Redirect to actual opportunity link
    window.location.href = opportunity.know_more_link;
  }, [opportunity, user, telegramUsername]);

  return (
    <StatusSection title="Redirecting to opportunity" success={true}>
      <p>Taking you to the opportunity</p>
    </StatusSection>
  );
}

