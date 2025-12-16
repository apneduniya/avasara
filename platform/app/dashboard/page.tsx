import DashboardOpportunities from "@/components/sections/dashboard/opportunities";
import DashboardSidebar from "@/components/sections/dashboard/sidebar";


export default function DashboardPage() {
    return (
        <>
            <DashboardOpportunities type={undefined} />
            <DashboardSidebar />
        </>
    );
}


