"use client";

import { useEffect } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import { useAuth } from "@/hooks/use-auth";
import posthog from "posthog-js";
import { trackGA4Event } from "@/lib/analytics";
import StatusSection from "@/components/sections/status";
import { OpportunitiesService } from "@/services/opportunities";
import OpportunitySection from "@/components/sections/opportunity";
import { ISingleOpportunity } from "@/types/opportunities";
import Navbar from "@/components/layout/navbar";
import DashboardNav from "@/components/layout/dashboard-nav";
import Footer from "@/components/layout/footer";

interface OpportunityRedirectClientProps {
  slug: string;
  opportunity: ISingleOpportunity; // Using any for now to avoid re-defining the whole interface
  telegramUsername?: string | null;
  isAuthenticated?: boolean;
}

export default function OpportunityClient({
  slug,
  opportunity,
  telegramUsername,
  isAuthenticated,
}: OpportunityRedirectClientProps) {
  const searchParams = useSearchParams();
  const { user } = useAuth();
  const router = useRouter();

  const url = `${process.env.NEXT_PUBLIC_APP_URL}opportunities/${slug}`;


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
      opportunity_type: opportunity.opportunity_type,
      opportunity_title: opportunity.title,
      // Include attribution data for GA4
      source,
      campaign: utmCampaign,
      medium: utmMedium,
      match_score: parsedMatchScore?.toString(),
    });


    if (searchParams.get('redirect') === 'true') {
      opportunityService.getClickRedirectUrl(slug)
        .then((response) => {
          if (response.success && response.data?.redirect_url) {
            router.push(response.data.redirect_url);
          } else if (!response.success && response.data?.redirect_url) {
            router.push(`${response.data.redirect_url}?redirect_to=${encodeURIComponent(url)}`);
          }
        })
        .catch((error) => {
          console.error("Failed to get redirect URL:", error);
        });
    }
  }, [opportunity, user, telegramUsername, searchParams]);

  if (searchParams.get('redirect') === 'true') {
    return (
      <StatusSection title="Redirecting to opportunity" success={true}>
        <p>Taking you to the opportunity</p>
      </StatusSection>
    );
  }

  return (
    <>
      {isAuthenticated || user ? <DashboardNav bottomBorder /> : <Navbar bottomBorder />}
      <main className="flex flex-col gap-32 w-full h-full">
        <OpportunitySection opportunity={opportunity} url={url} />
      </main>
      <Footer />
    </>
  );
}

