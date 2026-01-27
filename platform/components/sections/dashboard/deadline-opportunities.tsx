"use client";

import { MiniOpportunityCard, MiniOpportunityCardSkeleton } from "@/components/common/cards/opportunity";
import { useAuth } from "@/hooks/use-auth";
import { useOpportunitiesForYou } from "@/hooks/use-opportunities";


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
          <h1 className="font-semibold text-2xl text-black">In next 7 days</h1>
          <MiniOpportunityCardSkeleton />
          <MiniOpportunityCardSkeleton />
        </div>
      </>
    );

  if (opportunities.length === 0) return <></>;

  // Sort opportunities by deadline in ascending order (closest deadline first)
  opportunities.sort((a, b) => {
    return new Date(a.deadline).getTime() - new Date(b.deadline).getTime();
  });

  return (
    <>
      <div className="flex flex-col gap-5">
        <h1 className="font-semibold text-2xl text-black">In next 7 days</h1>
        {opportunities.map((opportunity) => (
          <MiniOpportunityCard key={opportunity.id} opportunity={opportunity} />
        ))}
      </div>
    </>
  );
}
