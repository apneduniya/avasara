import DashboardOpportunities from "@/components/sections/dashboard/opportunities";
import DashboardSidebar from "@/components/sections/dashboard/sidebar";


export default function DashboardEventsPage() {
    return (
        <>
            <DashboardOpportunities type="events" heading="Events" />
            <DashboardSidebar />
        </>
    );
}


