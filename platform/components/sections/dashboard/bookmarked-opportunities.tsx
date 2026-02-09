"use client";

import { MiniOpportunityCard, MiniOpportunityCardSkeleton } from "@/components/common/cards/opportunity";
import { useAuth } from "@/hooks/use-auth";
import { useBookmarkedOpportunities } from "@/hooks/use-opportunities";
import Link from "next/link";
import { ArrowRightIcon } from "lucide-react";


export default function BookmarkedOpportunities() {
    const { userId, isLoading: isAuthLoading } = useAuth();
    const {
        opportunities,
        isLoading: isOpportunitiesLoading,
    } = useBookmarkedOpportunities({}, !!userId);

    if (isAuthLoading || isOpportunitiesLoading)
        return (
            <>
                <div className="flex flex-col gap-5">
                    <div className="flex items-center justify-between">
                        <h1 className="font-semibold text-2xl text-black">Bookmarks</h1>
                    </div>
                    <MiniOpportunityCardSkeleton variant="bookmarked" />
                    <MiniOpportunityCardSkeleton variant="bookmarked" />
                    <MiniOpportunityCardSkeleton variant="bookmarked" />
                </div>
            </>
        );

    if (opportunities.length === 0) return <></>;

    // Take only top 3
    const topOpportunities = opportunities.slice(0, 3);

    return (
        <>
            <div className="flex flex-col gap-5">
                <div className="flex items-baseline justify-between">
                    <h1 className="font-semibold text-2xl text-black">Bookmarks</h1>
                    {opportunities.length > 3 && (
                        <Link
                            href="/dashboard/bookmarked"
                            className="text-blue-primary hover:underline text-sm font-medium flex items-center gap-1"
                        >
                            View all
                            <ArrowRightIcon className="w-4 h-4" />
                        </Link>
                    )}
                </div>
                {topOpportunities.map((opportunity) => (
                    <MiniOpportunityCard key={opportunity.id} opportunity={opportunity} variant="bookmarked" />
                ))}
            </div>
        </>
    );
}
