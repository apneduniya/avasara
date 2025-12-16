"use client";

import { useAuth } from "@/hooks/use-auth";
import { useOpportunitiesForYou } from "@/hooks/use-opportunities";
import Loading from "@/components/common/loading";
import OpportunityCard from "@/components/common/cards/opportunity";
import { OpportunityTypeFilter } from "@/types/opportunities";
import MicroCopy from "@/components/common/micro-copy";


interface DashboardOpportunitiesProps {
    type?: OpportunityTypeFilter;
    heading?: string;
}

export default function DashboardOpportunities({ type, heading }: DashboardOpportunitiesProps) {
    const { userId, isLoading: isAuthLoading } = useAuth();
    const { opportunities, isLoading: isOpportunitiesLoading, error } = useOpportunitiesForYou(userId!, { type });

    if (isAuthLoading || isOpportunitiesLoading) return <div className="flex-1 flex items-center justify-center">
        <Loading description="Finding personalized opportunities just for you" className="!relative" />
    </div>;

    return (
        <>
            <section id="dashboard-opportunities" className="w-[70%] flex-1 bg-[#F8F8F8] p-7 rounded-tl-4xl rounded-bl-4xl overflow-y-auto custom-scrollbar flex flex-col">

                <h1 className="font-semibold text-4xl text-black">{heading || "Opportunities handpicked for you"}</h1>

                {/** Error and No Opportunities Message */}
                {error && <div className="flex-1 flex items-center justify-center">
                    <MicroCopy text="Something went wrong while finding personalized opportunities" />
                </div>}
                {opportunities.length === 0 && <div className="flex-1 flex items-center justify-center">
                    <MicroCopy text="No opportunities found" />
                </div>}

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


