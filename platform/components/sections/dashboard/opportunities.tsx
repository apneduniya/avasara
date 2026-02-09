"use client";

import { Suspense, useEffect, useRef, useState } from "react";
import { useAuth } from "@/hooks/use-auth";
import { useSmartOpportunities, useBookmarkedOpportunities } from "@/hooks/use-opportunities";
import OpportunityCard, { OpportunityCardSkeleton } from "@/components/common/cards/opportunity";
import { OpportunityTypeFilter, OpportunityDeadlineFilter } from "@/types/opportunities";
import MicroCopy from "@/components/common/micro-copy";
import posthog from "posthog-js";
import { trackGA4Event } from "@/lib/analytics";
import TransparentButton from "@/components/common/buttons/transparent";
import { ChevronLeftIcon, ChevronRightIcon } from "lucide-react";

import { useRouter, useSearchParams } from "next/navigation";

interface DashboardOpportunitiesProps {
  type?: OpportunityTypeFilter;
  deadline?: OpportunityDeadlineFilter;
  heading?: string;
  isBookmarked?: boolean;
}

function DashboardOpportunitiesContent({
  type,
  deadline,
  heading,
  isBookmarked,
}: DashboardOpportunitiesProps) {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { userId, isLoading: isAuthLoading } = useAuth();

  // Initialize page from URL or default to 1
  const [currentPage, setCurrentPage] = useState(() => {
    const page = searchParams.get("page");
    return page ? parseInt(page, 10) : 1;
  });

  const smartOpportunities = useSmartOpportunities(
    userId || "",
    { page: currentPage, type, deadline },
    !!userId && !isBookmarked
  );

  const bookmarkedOpportunities = useBookmarkedOpportunities(
    { page: currentPage, type, deadline },
    !!userId && !!isBookmarked
  );

  const {
    opportunities,
    pagination,
    isLoading: isOpportunitiesLoading,
    isRecomputing,
    error,
    hasNextPage,
  } = isBookmarked ? bookmarkedOpportunities : smartOpportunities;

  const sessionStartRef = useRef<number>(Date.now());
  const opportunitiesViewedRef = useRef<Set<string>>(new Set());

  // Sync state with URL changes (e.g., back button)
  useEffect(() => {
    const page = searchParams.get("page");
    const pageNum = page ? parseInt(page, 10) : 1;
    if (pageNum !== currentPage) {
      setCurrentPage(pageNum);
    }
  }, [searchParams]);

  // Update URL when page changes
  const handlePageChange = (newPage: number) => {
    setCurrentPage(newPage);
    const params = new URLSearchParams(searchParams.toString());
    if (newPage === 1) {
      params.delete("page");
    } else {
      params.set("page", newPage.toString());
    }
    const query = params.toString();
    router.push(query ? `?${query}` : window.location.pathname, { scroll: false });
  };

  // Reset to page 1 when type changes
  useEffect(() => {
    handlePageChange(1);
  }, [type]);

  // Scroll to top when page changes
  useEffect(() => {
    window.scrollTo({ top: 0, behavior: "smooth" });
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
    const listId = isBookmarked ? "bookmarked" : (type || "for-you");
    const listName = isBookmarked
      ? "Bookmarked Opportunities"
      : (type
        ? `${type.charAt(0).toUpperCase() + type.slice(1)} Opportunities`
        : "Opportunities handpicked for you");

    trackGA4Event("view_item_list", {
      item_list_id: listId,
      item_list_name: listName,
      items: opportunities.slice(0, 10).map(opp => ({
        item_id: opp.view_link,
        item_name: opp.title,
        item_category: opp.opportunity_type,
      })),
    });
  }
}, [type, deadline, isAuthLoading, isOpportunitiesLoading, opportunities.length, currentPage, isBookmarked]);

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

  return (
    <>
      <section
        id="dashboard-opportunities"
        className="w-[70%] flex-1 flex flex-col"
      >
        <h1 className="font-semibold my-4 md:my-7 text-2xl md:text-4xl text-black">
          {isRecomputing && !heading ? "All Opportunities" : (heading || "Opportunities handpicked for you")}
        </h1>

        {isRecomputing && opportunities.length > 0 && (
          <div className="mb-4 p-3 bg-blue-50 border border-blue-100 rounded-lg">
            <p className="text-sm text-blue-700">
              We&apos;re still personalizing your feed. Showing all opportunities in the meantime.
            </p>
          </div>
        )}

        {/** Error and No Opportunities Message */}
        {error && (
          <div className="flex-1 flex items-center justify-center">
            <MicroCopy text="Something went wrong while finding personalized opportunities" />
            {process.env.NODE_ENV === "development" && (
              <p className="text-xs text-red-500 mt-2">{error.message}</p>
            )}
          </div>
        )}
        {!error && !isAuthLoading && !isOpportunitiesLoading && opportunities.length === 0 && (
          <div className="flex-1 flex items-center justify-center">
            <MicroCopy text="No opportunities found" />
          </div>
        )}

        <div className="flex flex-col gap-3">
          {opportunities.map((opportunity) => (
            <OpportunityCard key={opportunity.view_link.split("/").pop()} opportunity={opportunity} />
          ))}
          {
            (isAuthLoading || isOpportunitiesLoading) && (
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
                    handlePageChange(currentPage - 1);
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
                    handlePageChange(currentPage + 1);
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

export default function DashboardOpportunities(
  props: DashboardOpportunitiesProps
) {
  return (
    <Suspense
      fallback={
        <section
          id="dashboard-opportunities"
          className="w-[70%] flex-1 flex flex-col"
        >
          <h1 className="font-semibold my-4 md:my-7 text-2xl md:text-4xl text-black">
            {props.heading || "Opportunities handpicked for you"}
          </h1>
          <div className="flex flex-col gap-3">
            <OpportunityCardSkeleton />
            <OpportunityCardSkeleton />
            <OpportunityCardSkeleton />
          </div>
        </section>
      }
    >
      <DashboardOpportunitiesContent {...props} />
    </Suspense>
  );
}
