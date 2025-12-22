"use client";

import { MiniOpportunityCard } from "@/components/common/cards/opportunity";
import { useAuth } from "@/hooks/use-auth";
import { useOpportunitiesForYou } from "@/hooks/use-opportunities";
import { Skeleton } from "@/components/ui/skeleton";


export default function DeadlineOpportunities() {
    const { userId, isLoading: isAuthLoading } = useAuth();
    const { opportunities, isLoading: isOpportunitiesLoading, error } = useOpportunitiesForYou(userId!, { deadline: "week" });

    if (isAuthLoading || isOpportunitiesLoading) return (
        <>
            <div className="flex flex-col gap-5">
                <h1 className="font-semibold text-2xl text-black">In next 7 days</h1>
                <Skeleton className="w-full h-22 rounded-4xl" />
                <Skeleton className="w-full h-22 rounded-4xl" />
                <Skeleton className="w-full h-22 rounded-4xl" />
            </div>
        </>
    );

    if (opportunities.length === 0) return <></>;

    return (
        <>
            <div className="flex flex-col gap-5">
                <h1 className="font-semibold text-2xl text-black">In next 7 days</h1>
                {
                    opportunities.map((opportunity) => (
                        <MiniOpportunityCard key={opportunity.id} opportunity={opportunity} />
                    ))
                }
            </div>
        </>
    )
}


