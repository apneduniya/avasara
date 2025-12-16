import DashboardOpportunities from "@/components/sections/dashboard/opportunities";
import DashboardSidebar from "@/components/sections/dashboard/sidebar";


export default function DashboardGrantsPage() {
    return (
        <>
            <DashboardOpportunities type="grants" heading="Grants" />
            <DashboardSidebar />
        </>
    );
}


