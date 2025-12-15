import DashboardOutlet from "@/components/layout/dashboard";
import DashboardOpportunities from "@/components/sections/dashboard/opportunities";
import OpportunityStatsCard from "@/components/common/cards/opportunity-stats";
import DeadlineOpportunities from "@/components/sections/dashboard/deadline-opportunities";


export default function DashboardPage() {

    return (
        <>
            <DashboardOutlet>
                <section id="dashboard-opportunities" className="w-[70%] flex-1 bg-[#F8F8F8] p-7 rounded-tl-4xl rounded-bl-4xl overflow-y-auto custom-scrollbar">
                    <h1 className="font-semibold text-4xl text-black">Opportunities handpicked for you</h1>
                    <DashboardOpportunities />
                </section>
                <section id="dashboard-sidebar" className="w-[30%] flex-1 max-w-[440px] bg-[#EFEFEF] rounded-tr-4xl rounded-br-4xl flex flex-col gap-7 p-7">
                    <OpportunityStatsCard />
                    <DeadlineOpportunities />
                </section>
            </DashboardOutlet>
        </>
    );
}


