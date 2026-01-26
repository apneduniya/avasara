"use client";

import { useEffect } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { useAuth } from "@/hooks/use-auth";
import posthog from "posthog-js";
import { trackGA4Event } from "@/lib/analytics";
import StatusSection from "@/components/sections/status";
import { OpportunitiesService } from "@/services/opportunities";

interface OpportunityRedirectClientProps {
  slug: string;
  opportunity: {
    id: number;
    title: string;
    know_more_link: string;
    type: string;
  };
  telegramUsername?: string | null;
}

export default function OpportunityRedirectClient({
  slug,
  opportunity,
  telegramUsername,
}: OpportunityRedirectClientProps) {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { user } = useAuth();
  

  useEffect(() => {
    // Extract UTM and tracking parameters from URL
    const utmSource = searchParams.get('utm_source');
    const utmMedium = searchParams.get('utm_medium');
    const utmCampaign = searchParams.get('utm_campaign');
    const matchScore = searchParams.get('match_score');
    const opportunityIdParam = searchParams.get('opportunity_id');
    
    const opportunityService = new OpportunitiesService();

    // Debug logging in development
    if (process.env.NODE_ENV === 'development') {
      console.log('📊 Tracking parameters extracted:', {
        utmSource,
        utmMedium,
        utmCampaign,
        matchScore,
        telegramUsername,
        opportunityIdParam,
      });
    }

    // Parse and validate match score
    let parsedMatchScore: number | undefined;
    if (matchScore) {
      const score = parseInt(matchScore);
      parsedMatchScore = isNaN(score) ? undefined : score;
    }

    // Determine source with UTM fallback
    const source = utmSource || (telegramUsername ? "telegram" : "web");

    // Track view event in PostHog (product analytics)
    if (user?.id) {
      try {
        posthog.capture("opportunity_viewed", {
          opportunity_id: opportunity.id,
          opportunity_title: opportunity.title,
          source,
          utm_source: utmSource,
          utm_medium: utmMedium,
          utm_campaign: utmCampaign,
          match_score: parsedMatchScore,
          telegram_username: telegramUsername,
          // Attribution data for funnel analysis
          attribution: {
            source,
            campaign: utmCampaign,
            medium: utmMedium,
            match_quality: parsedMatchScore ? `${parsedMatchScore}% match` : undefined,
          }
        });
      } catch (e) {
        console.warn("Failed to track PostHog event:", e);
      }
    }

    // View opportunity in the backend
    try {
      Promise.resolve(opportunityService.viewOpportunity(slug));
    } catch (error) {
      console.error("Failed to track view in the backend:", error);
    }

    // Track GA4 opportunity_view event (SEO/business metric)
    trackGA4Event("opportunity_view", {
      opportunity_id: opportunity.id.toString(),
      opportunity_type: opportunity.type,
      opportunity_title: opportunity.title,
      // Include attribution data for GA4
      source,
      campaign: utmCampaign,
      medium: utmMedium,
      match_score: parsedMatchScore?.toString(),
    });

    // Redirect to actual opportunity link
    window.location.href = opportunity.know_more_link;
  }, [opportunity, user, telegramUsername, searchParams]);

  return (
    <StatusSection title="Redirecting to opportunity" success={true}>
      <p>Taking you to the opportunity</p>
    </StatusSection>
  );
}

