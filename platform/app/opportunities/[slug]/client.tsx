"use client";

import { useEffect } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { useAuth } from "@/hooks/use-auth";
import posthog from "posthog-js";
import { trackGA4Event } from "@/lib/analytics";
import StatusSection from "@/components/sections/status";

interface OpportunityRedirectClientProps {
  opportunity: {
    id: number;
    title: string;
    know_more_link: string;
    type: string;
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
    // Track view event in PostHog (product analytics)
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

    // Track GA4 opportunity_view event (SEO/business metric)
    trackGA4Event("opportunity_view", {
      opportunity_id: opportunity.id.toString(),
      opportunity_type: opportunity.type,
      opportunity_title: opportunity.title,
    });

    // Redirect to actual opportunity link
    window.location.href = opportunity.know_more_link;
  }, [opportunity, user, telegramUsername]);

  return (
    <StatusSection title="Redirecting to opportunity" success={true}>
      <p>Taking you to the opportunity</p>
    </StatusSection>
  );
}

