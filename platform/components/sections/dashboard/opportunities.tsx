"use client";

import { useEffect, useRef, useState } from "react";
import { useAuth } from "@/hooks/use-auth";
import { useOpportunitiesForYou, useOpportunities } from "@/hooks/use-opportunities";
import Loading from "@/components/common/loading";
import OpportunityCard, { OpportunityCardSkeleton } from "@/components/common/cards/opportunity";
import { OpportunityTypeFilter } from "@/types/opportunities";
import MicroCopy from "@/components/common/micro-copy";
import posthog from "posthog-js";
import { trackGA4Event } from "@/lib/analytics";
import TransparentButton from "@/components/common/buttons/transparent";
import { ChevronLeftIcon, ChevronRightIcon } from "lucide-react";

interface DashboardOpportunitiesProps {
  type?: OpportunityTypeFilter;
  heading?: string;
}

export default function DashboardOpportunities({
  type,
  heading,
}: DashboardOpportunitiesProps) {
  const { userId, isLoading: isAuthLoading } = useAuth();
  const [currentPage, setCurrentPage] = useState(1);
  
  // Use non-personalized endpoint for category pages (when type is specified)
  // Use personalized endpoint for "for-you" page (when type is not specified)
  const usePersonalized = !type && !!userId;
  
  const personalizedData = useOpportunitiesForYou(
    userId || "", 
    { page: currentPage },
    usePersonalized
  );
  const allData = useOpportunities(
    { page: currentPage, type },
    !usePersonalized
  );
  
  const {
    opportunities,
    pagination,
    isLoading: isOpportunitiesLoading,
    error,
    hasNextPage,
  } = usePersonalized ? personalizedData : allData;

  const sessionStartRef = useRef<number>(Date.now());
  const opportunitiesViewedRef = useRef<Set<string>>(new Set());

  // Reset to page 1 when type changes
  useEffect(() => {
    setCurrentPage(1);
  }, [type]);

  // Scroll to top when page changes
  useEffect(() => {
    const section = document.getElementById("dashboard-opportunities");
    if (section) {
      section.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }, [currentPage]);

  // Track dashboard section view
  useEffect(() => {
    if (!isAuthLoading && !isOpportunitiesLoading) {
      posthog.capture("dashboard_section_viewed", {
        section: type || "for-you",
        opportunities_count: opportunities.length,
        page: currentPage,
      });

      // Track GA4 view_item_list event (SEO/business metric)
      const listId = type || "for-you";
      const listName = type 
        ? `${type.charAt(0).toUpperCase() + type.slice(1)} Opportunities`
        : "All Opportunities";
      
      trackGA4Event("view_item_list", {
        item_list_id: listId,
        item_list_name: listName,
        items: opportunities.slice(0, 10).map(opp => ({
          item_id: opp.id.toString(),
          item_name: opp.title,
          item_category: opp.opportunity_type,
        })),
      });
    }
  }, [type, isAuthLoading, isOpportunitiesLoading, opportunities.length, currentPage]);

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

  // if ((usePersonalized && isAuthLoading) || isOpportunitiesLoading)
  //   return (
  //     <div className="flex-1 flex items-center justify-center max-h-dvh">
  //       <Loading
  //         description={usePersonalized ? "Finding personalized opportunities just for you" : `Mining ${type || "all"} opportunities from the internet`}
  //         className="!relative"
  //       />
  //     </div>
  //   );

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
            {process.env.NODE_ENV === "development" && (
              <p className="text-xs text-red-500 mt-2">{error.message}</p>
            )}
          </div>
        )}
        {!error && !isOpportunitiesLoading && opportunities.length === 0 && (
          <div className="flex-1 flex items-center justify-center">
            <MicroCopy text="No opportunities found" />
          </div>
        )}

        <div className="flex flex-col gap-3">
          {opportunities.map((opportunity) => (
            <OpportunityCard key={opportunity.id} opportunity={opportunity} />
          ))}
          {
            ((usePersonalized && isAuthLoading) || isOpportunitiesLoading) && (
              <>
                <OpportunityCardSkeleton />
                <OpportunityCardSkeleton />
                <OpportunityCardSkeleton />
              </>
            )
          }
        </div>

        {pagination && pagination.totalPages && pagination.totalPages > 1 && (
          <div className="w-full flex items-center justify-center py-6">
            <div className="w-full flex items-center justify-around gap-2">
              {/** Previous Button */}
              <TransparentButton
                onClick={() => {
                  if (currentPage > 1) {
                    setCurrentPage((prev) => prev - 1);
                  }
                }}
                className={
                  currentPage === 1
                    ? "opacity-50 cursor-not-allowed"
                    : ""
                }
              >
                <ChevronLeftIcon className="w-3 h-3 md:w-4 md:h-4" />
                <span className="text-center text-xs md:text-sm">Previous</span>
              </TransparentButton>

              {/** Page Number */}
              <div className="text-center text-xs md:text-sm text-gray-600">
                Page {pagination.currentPage} of {pagination.totalPages} (
                {pagination.totalCount} total)
              </div>

              {/** Next Button */}
              <TransparentButton
                onClick={() => {
                  if (hasNextPage) {
                    setCurrentPage((prev) => prev + 1);
                  }
                }}
                className={
                  !hasNextPage
                    ? "opacity-50 cursor-not-allowed"
                    : ""
                }
              >
                <span className="text-center text-xs md:text-sm">Next</span>
                <ChevronRightIcon className="w-3 h-3 md:w-4 md:h-4" />
              </TransparentButton>
            </div>
          </div>
        )}
      </section>
    </>
  );
}
