import OpportunityStatsCard from "@/components/common/cards/opportunity-stats";
import DeadlineOpportunities from "@/components/sections/dashboard/deadline-opportunities";
import BookmarkedOpportunities from "@/components/sections/dashboard/bookmarked-opportunities";

export default function DashboardSidebar() {
  return (
    <>
      <aside
        id="dashboard-sidebar"
        className="w-[30%] flex-1 max-w-[440px] border-l border-slate-200 flex flex-col gap-7 p-7 overflow-y-auto custom-scrollbar"
      >
        <OpportunityStatsCard />
        <DeadlineOpportunities />
        <BookmarkedOpportunities />
      </aside>
    </>
  );
}
