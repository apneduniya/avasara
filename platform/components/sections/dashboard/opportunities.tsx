"use client";

import { useEffect, useRef } from "react";
import { useAuth } from "@/hooks/use-auth";
import { useOpportunitiesForYou } from "@/hooks/use-opportunities";
import Loading from "@/components/common/loading";
import OpportunityCard from "@/components/common/cards/opportunity";
import { OpportunityTypeFilter } from "@/types/opportunities";
import MicroCopy from "@/components/common/micro-copy";
import posthog from "posthog-js";

interface DashboardOpportunitiesProps {
  type?: OpportunityTypeFilter;
  heading?: string;
}

export default function DashboardOpportunities({
  type,
  heading,
}: DashboardOpportunitiesProps) {
  const { userId, isLoading: isAuthLoading } = useAuth();
  const {
    opportunities,
    isLoading: isOpportunitiesLoading,
    error,
  } = useOpportunitiesForYou(userId!, { type });

  const sessionStartRef = useRef<number>(Date.now());
  const opportunitiesViewedRef = useRef<Set<string>>(new Set());

  // Track dashboard section view
  useEffect(() => {
    if (!isAuthLoading && !isOpportunitiesLoading) {
      posthog.capture("dashboard_section_viewed", {
        section: type || "for-you",
        opportunities_count: opportunities.length,
      });
    }
  }, [type, isAuthLoading, isOpportunitiesLoading, opportunities.length]);

  // Track errors
  useEffect(() => {
    if (error) {
      posthog.capture("opportunities_load_failed", {
        section: type || "for-you",
        error_message: error.message || "Unknown error",
      });
    }
  }, [error, type]);

  // Track session engagement on unmount
  useEffect(() => {
    return () => {
      const sessionDuration = Date.now() - sessionStartRef.current;
      if (opportunitiesViewedRef.current.size > 0) {
        posthog.capture("session_engaged", {
          section: type || "for-you",
          opportunities_viewed: opportunitiesViewedRef.current.size,
          time_spent_seconds: Math.round(sessionDuration / 1000),
        });
      }
    };
  }, [type]);

  if (isAuthLoading || isOpportunitiesLoading)
    return (
      <div className="flex-1 flex items-center justify-center">
        <Loading
          description="Finding personalized opportunities just for you"
          className="!relative"
        />
      </div>
    );

  return (
    <>
      <section
        id="dashboard-opportunities"
        className="w-[70%] flex-1 flex flex-col"
      >
        <h1 className="font-semibold my-4 md:my-7 text-2xl md:text-4xl text-black">
          {heading || "Opportunities handpicked for you"}
        </h1>

        {/** Error and No Opportunities Message */}
        {error && (
          <div className="flex-1 flex items-center justify-center">
            <MicroCopy text="Something went wrong while finding personalized opportunities" />
          </div>
        )}
        {opportunities.length === 0 && (
          <div className="flex-1 flex items-center justify-center">
            <MicroCopy text="No opportunities found" />
          </div>
        )}

        <div className="flex flex-col gap-3">
          {opportunities.map((opportunity) => (
            <OpportunityCard key={opportunity.id} opportunity={opportunity} />
          ))}
        </div>
      </section>
    </>
  );
}
