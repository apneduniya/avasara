import DashboardOpportunities from "@/components/sections/dashboard/opportunities";

export default function NextWeekOpportunitiesPage() {
    return (
        <>
            <DashboardOpportunities
                deadline="week"
                heading="Ending in next 7 days"
            />
        </>
    );
}
