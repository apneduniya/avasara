import OpportunityStatsCard from "@/components/common/cards/opportunity-stats";
import DeadlineOpportunities from "@/components/sections/dashboard/deadline-opportunities";


export default function DashboardSidebar() {
    return (
        <>
            <section id="dashboard-sidebar" className="w-[30%] flex-1 max-w-[440px] bg-[#EFEFEF] rounded-tr-4xl rounded-br-4xl flex flex-col gap-7 p-7 overflow-y-auto custom-scrollbar">
                <OpportunityStatsCard />
                <DeadlineOpportunities />
            </section>
        </>
    )
}


