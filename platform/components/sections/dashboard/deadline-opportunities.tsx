"use client";

import { MiniOpportunityCard, MiniOpportunityCardSkeleton } from "@/components/common/cards/opportunity";
import { useAuth } from "@/hooks/use-auth";
import { useOpportunitiesForYou } from "@/hooks/use-opportunities";
import Link from "next/link";
import { ArrowRightIcon } from "lucide-react";


export default function DeadlineOpportunities() {
  const { userId, isLoading: isAuthLoading } = useAuth();
  const {
    opportunities,
    isLoading: isOpportunitiesLoading,
    error,
  } = useOpportunitiesForYou(userId!, { deadline: "week" });

  if (isAuthLoading || isOpportunitiesLoading)
    return (
      <>
        <div className="flex flex-col gap-5">
          <div className="flex items-center justify-between">
            <h1 className="font-semibold text-2xl text-black">In next 7 days</h1>
          </div>
          <MiniOpportunityCardSkeleton />
          <MiniOpportunityCardSkeleton />
          <MiniOpportunityCardSkeleton />
        </div>
      </>
    );

  if (opportunities.length === 0) return <></>;

  // Sort opportunities by deadline in ascending order (closest deadline first)
  const sortedOpportunities = [...opportunities].sort((a, b) => {
    const timeA = a.deadline ? new Date(a.deadline).getTime() : 0;
    const timeB = b.deadline ? new Date(b.deadline).getTime() : 0;
    return timeA - timeB;
  });

  // Take only top 3
  const topOpportunities = sortedOpportunities.slice(0, 3);

  return (
    <>
      <div className="flex flex-col gap-5">
        <div className="flex items-baseline justify-between">
          <h1 className="font-semibold text-2xl text-black">In next 7 days</h1>
          {opportunities.length > 3 && (
            <Link
              href="/dashboard/next-week"
              className="text-blue-primary hover:underline text-sm font-medium flex items-center gap-1"
            >
              View all
              <ArrowRightIcon className="w-4 h-4" />
            </Link>
          )}
        </div>
        {topOpportunities.map((opportunity) => (
          <MiniOpportunityCard key={opportunity.id} opportunity={opportunity} />
        ))}
      </div>
    </>
  );
}

