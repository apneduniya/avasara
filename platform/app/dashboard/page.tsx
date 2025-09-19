import DashboardNavbar from "@/components/layout/dashboard/navbar";
import DashboardOpportunities from "@/components/sections/dashboard/opportunities";


export default function DashboardPage() {

    return (
        <>
            <DashboardNavbar />
            <div className="px-2 py-8 lg:px-6 max-w-7xl mx-auto">
                <DashboardOpportunities />
            </div>
        </>
    );
}


