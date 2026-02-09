import DashboardOpportunities from "@/components/sections/dashboard/opportunities";

export default function BookmarkedOpportunitiesPage() {
    return (
        <>
            <DashboardOpportunities
                isBookmarked={true}
                heading="Bookmarked Opportunities"
            />
        </>
    );
}
