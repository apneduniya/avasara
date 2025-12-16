import DashboardOpportunities from "@/components/sections/dashboard/opportunities";
import DashboardSidebar from "@/components/sections/dashboard/sidebar";


export default function DashboardBountiesPage() {
    return (
        <>
            <DashboardOpportunities type="bounties" heading="Bounties" />
            <DashboardSidebar />
        </>
    );
}


