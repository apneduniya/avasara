import DashboardOpportunities from "@/components/sections/dashboard/opportunities";

export default function LikedOpportunitiesPage() {
    return (
        <>
            <DashboardOpportunities
                isLiked={true}
                heading="Liked Opportunities"
            />
        </>
    );
}
