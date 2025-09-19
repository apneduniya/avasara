"use client";

import { useAuth } from "@/hooks/use-auth";
import { useOpportunitiesForYou } from "@/hooks/use-opportunities";
import Loading from "@/components/common/loading";
import StatusSection from "../status";
import OpportunityCard from "@/components/common/cards/opportunity";


export default function DashboardOpportunities() {
    const { userId, isLoading: isAuthLoading } = useAuth();
    const { opportunities, isLoading: isOpportunitiesLoading, error } = useOpportunitiesForYou(userId!);

    if (isAuthLoading || isOpportunitiesLoading) return <Loading description="Fetching personalized opportunities just for you" />;

    if (error) return <StatusSection title="Failed to fetch personalized opportunities" success={false}>
        <p>Something went wrong while fetching personalized opportunities</p>
        <p>Contact support if the problem persists</p>
    </StatusSection>;

    return (
        <>
            <section id="dashboard-opportunities">
                <div className="flex flex-col gap-2">
                    <h1 className="text-3xl font-bold">
                        Opportunities handpicked for you
                    </h1>
                    <p className="text-gray-500 text-lg">
                        Curated in real-time based on your skills and activity
                    </p>
                </div>
                <div className="flex flex-col gap-6 mt-8">
                    {
                        opportunities.map((opportunity) => (
                            <OpportunityCard key={opportunity.id} opportunity={opportunity} />
                        ))
                    }
                </div>
            </section>
        </>
    );
}


