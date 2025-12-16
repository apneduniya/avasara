import DashboardOpportunities from "@/components/sections/dashboard/opportunities";
import DashboardSidebar from "@/components/sections/dashboard/sidebar";


export default function DashboardProjectsPage() {
    return (
        <>
            <DashboardOpportunities type="projects" heading="Projects" />
            <DashboardSidebar />
        </>
    );
}


