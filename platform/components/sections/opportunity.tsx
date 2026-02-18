"use client";

import { ISingleOpportunity, JobDetails, InternshipDetails, FreelanceDetails, HackathonDetails, ScholarshipDetails, FellowshipDetails, GrantDetails, EventDetails, OtherDetailsData } from "@/types/opportunities";
import { CompanyLogo } from "@/components/common/logo/company-logo";
import posthog from "posthog-js";
import { useState } from "react";
import { trackGA4Event } from "@/lib/analytics";
import { OpportunitiesService } from "@/services/opportunities";
import { ArrowUpIcon, CalendarIcon, MapPin, Share2Icon } from "lucide-react";
import formatDeadline from "@/utils/format-deadline";
import formatOrdinalDate from "@/utils/format-ordinal-date";
import { differenceInCalendarDays } from "date-fns";
import { cn } from "@/lib/utils";
import { ShareDialog } from "@/components/common/dialog/share";
import { useRouter } from "next/navigation";
import { openNewTab } from "@/utils/open-new-tab";


interface OpportunitySectionProps {
  opportunity: ISingleOpportunity;
  url: string;
}

export default function OpportunitySection({ opportunity, url }: OpportunitySectionProps) {
  if (!opportunity) return null;

  const [viewPending, setViewPending] = useState(false);
  const router = useRouter();
  const opportunitiesService = new OpportunitiesService();

  const handleViewClick = async () => {
    const slugOrId = opportunity.slug ?? opportunity.id;
    if (!slugOrId) return;

    posthog.capture("opportunity_viewed", {
      opportunity_id: opportunity.id,
      opportunity_title: opportunity.title,
      company_name: opportunity.company_name,
      opportunity_type: opportunity.opportunity_type,
      reward_amount: opportunity.formatted_reward_amount,
    });
    trackGA4Event("opportunity_click", {
      opportunity_id: opportunity.id.toString(),
      opportunity_type: opportunity.opportunity_type,
      link_text: "View",
    });

    setViewPending(true);
    
    openNewTab(async () => {
      const response = await opportunitiesService.getClickRedirectUrl(slugOrId.toString());
      if (response.success && response.data?.redirect_url) {
        return response.data.redirect_url;
      }
      if (!response.success && response.data?.redirect_url) {
        router.push(`${response.data.redirect_url}?redirect_to=${encodeURIComponent(url)}`);
        throw new Error("Redirect failed");
      }
      throw new Error("No redirect URL available");
    });
    
    setViewPending(false);
  };


  return (
    <>
      <section id="opportunity-section" className="w-full px-4 md:px-15 py-7 flex flex-col gap-7">
        {/** Header */}
        <div className="flex gap-7 items-center justify-between">
          <div className="flex gap-7">
            <div>
              <CompanyLogo
                src={opportunity.company_logo}
                alt={opportunity.company_name || ""}
                companyName={opportunity.company_name || ""}
              />
            </div>
            <div className="flex flex-col gap-2.5">
              <h1 className="text-lg md:text-xl font-medium">{opportunity.title}</h1>
              <span className="text-sm lg:text-sm font-light">By {opportunity.company_name || "[Redacted]"}</span>
            </div>
          </div>

        </div>
        <hr className="w-full border-slate-200" />
        {/** Body */}
        <div className="flex flex-col lg:flex-row gap-7 lg:gap-16 items-center lg:items-start justify-between">
          {/** Main Content */}
          <div className="flex flex-col gap-7 lg:gap-10 flex-1 w-full">
            {/** Description */}
            <DetailSection title="Description" content={opportunity.description} />

            {/** Additional Details */}
            <RenderDetails opportunity={opportunity} />
          </div>
          {/** Details */}
          <div className="w-full lg:max-w-98 p-6 flex flex-col gap-4 rounded-3xl border border-[#1B1B1B]/[10.2%]">
            <h2 className="sr-only">Opportunity Details</h2>
            {opportunity.formatted_reward_amount && <span className="text-2xl text-green-600">{opportunity.formatted_reward_amount}</span>}
            <OtherDetails
              opportunityType={opportunity.opportunity_type}
              deadline={opportunity.deadline || ""}
              location={opportunity.location || ""}
              timeCommitment={opportunity.time_commitment}
            />

            <div className="flex flex-col lg:flex-row gap-3 lg:gap-7 items-center">
              <button
                type="button"
                onClick={handleViewClick}
                disabled={viewPending}
                className="w-full justify-center bg-blue-primary text-white px-6 py-2.5 rounded flex items-center gap-3 cursor-pointer hover:bg-blue-primary/90 transition-colors border border-blue-primary disabled:opacity-70 disabled:cursor-not-allowed"
              >
                <span className="text-xs md:text-sm">View</span>
                <ArrowUpIcon className="w-3.5 h-3.5 md:w-4 md:h-4 rotate-45" />
              </button>
              <ShareDialog
                url={url}
                opportunity={opportunity}
                trigger={
                  <button
                    className="w-full px-6 py-2.5 flex gap-3 justify-center items-center border border-slate-200 cursor-pointer hover:bg-slate-100 transition-colors rounded"
                    onClick={() => {
                      // Optional: track when share button is clicked to open dialog
                      posthog.capture("opportunity_share_opened", {
                        opportunity_id: opportunity.id,
                        opportunity_title: opportunity.title,
                      });
                    }}
                  >
                    <Share2Icon className="w-3.5 h-3.5 text-slate-500" />
                    <span className="text-xs md:text-sm text-slate-500">Share</span>
                  </button>
                }
              />
            </div>
          </div>
        </div>
      </section>
    </>
  );
}


function RenderDetails({ opportunity }: { opportunity: ISingleOpportunity }) {
  const details = opportunity.details;
  if (!details) return null;

  switch (opportunity.opportunity_type) {
    case "job": {
      const d = details as JobDetails;
      return (
        <>
          <DetailSection title="Employment Type" content={d.employment_type} />
          <DetailSection title="Experience Level" content={d.experience_level} />
          <DetailSection title="Responsibilities" content={d.responsibilities} />
          <DetailSection title="Requirements" content={d.requirements} />
          <DetailSection title="Nice to Have" content={d.nice_to_have} />
        </>
      );
    }
    case "internship": {
      const d = details as InternshipDetails;
      return (
        <>
          <DetailSection title="Duration" content={d.duration} />
          <DetailSection title="Academic Requirement" content={d.academic_requirement} />
          <DetailSection title="Responsibilities" content={d.responsibilities} />
          <DetailSection title="Requirements" content={d.requirements} />
        </>
      );
    }
    case "freelance": {
      const d = details as FreelanceDetails;
      return (
        <>
          <DetailSection title="Project Scope" content={d.project_scope} />
          <DetailSection title="Deliverables" content={d.deliverables} />
          <DetailSection title="Timeline" content={d.timeline} />
          <DetailSection title="Payment Structure" content={d.payment_structure} />
        </>
      );
    }
    case "hackathon": {
      const d = details as HackathonDetails;
      return (
        <>
          <DetailSection title="Themes" content={d.themes} />
          <DetailSection title="Team Size" content={d.team_size} />
          <DetailSection title="Judging Criteria" content={d.judging_criteria} />
        </>
      );
    }
    case "scholarship": {
      const d = details as ScholarshipDetails;
      return (
        <>
          <DetailSection title="Academic Level" content={d.academic_level} />
          <DetailSection title="Eligibility Criteria" content={d.eligibility_criteria} />
          <DetailSection title="Required Documents" content={d.required_documents} />
          <DetailSection title="Duration of Support" content={d.duration_of_support} />
        </>
      );
    }
    case "fellowship": {
      const d = details as FellowshipDetails;
      return (
        <>
          {/* <DetailSection title="Duration" content={d.duration} /> */}
          <DetailSection title="Focus Area" content={d.focus_area} />
          <DetailSection title="Selection Process" content={d.selection_process} />
          <DetailSection title="Eligibility Criteria" content={d.eligibility_criteria} />
        </>
      );
    }
    case "grant": {
      const d = details as GrantDetails;
      return (
        <>
          <DetailSection title="Funding Purpose" content={d.funding_purpose} />
          <DetailSection title="Eligibility Criteria" content={d.eligibility_criteria} />
          <DetailSection title="Required Milestones" content={d.required_milestones} />
          <DetailSection title="Reporting Requirements" content={d.reporting_requirements} />
        </>
      );
    }
    case "events": {
      const d = details as EventDetails;
      return (
        <>
          <DetailSection title="Event Format" content={d.event_format} />
          {d.start_at && (
            <DetailSection
              title="Start Date"
              content={formatOrdinalDate(d.start_at)}
            />
          )}
          {d.end_at && (
            <DetailSection
              title="End Date"
              content={formatOrdinalDate(d.end_at)}
            />
          )}
          <DetailSection title="Agenda Highlights" content={d.agenda_highlights} />
          <DetailSection title="Location Type" content={d.location_type} />
        </>
      );
    }
    case "other": {
      const d = details as OtherDetailsData;
      return <DetailSection title="Key Highlights" content={d.key_highlights} />;
    }
    default:
      return null;
  }
}

function OtherDetails({
  opportunityType,
  deadline,
  location,
  timeCommitment,
}: {
  opportunityType: string;
  deadline: string;
  location: string;
  timeCommitment?: string | null;
}) {

  const isDeadlineLessThan7Days = differenceInCalendarDays(new Date(deadline), new Date()) < 7;
  const isExpired = differenceInCalendarDays(new Date(deadline), new Date()) < 0;
  return (
    <>
      <div className="flex flex-row items-center justify-between flex-wrap gap-4 lg:gap-0">
        <span className="font-light text-sm capitalize">{opportunityType}</span>
        {timeCommitment && <span className="font-light text-sm text-slate-500">• {timeCommitment}</span>}
        <div className="flex gap-1 items-center">
          <CalendarIcon className={cn("w-3.5 h-3.5", isExpired ? "text-slate-500" : isDeadlineLessThan7Days ? "text-[#741307]" : "text-black")} />
          <span className={cn("font-light text-sm text-black", isExpired ? "text-slate-500" : isDeadlineLessThan7Days && "text-[#741307]")}>
            {formatDeadline(deadline)}
          </span>
        </div>
        <div className="flex gap-1 items-center">
          <MapPin className="w-3.5 h-3.5 text-black" />
          <span className="font-light text-sm text-black capitalize">
            {location}
          </span>
        </div>
      </div>
    </>
  );
}

const DetailSection = ({ title, content }: { title: string, content: string | string[] | undefined | null }) => {
  if (!content || (Array.isArray(content) && content.length === 0)) return null;

  return (
    <div className="flex flex-col gap-2 lg:gap-2.5">
      <h2 className="text-sm text-slate-500 font-normal uppercase">{title}</h2>
      {Array.isArray(content) ? (
        <ul className="list-disc list-inside text-sm font-light flex flex-col gap-1.5 marker:text-slate-400">
          {content.map((item, index) => (
            <li key={index} className="leading-relaxed pl-1">
              <span className="relative -left-1">{item}</span>
            </li>
          ))}
        </ul>
      ) : (
        <p className="text-sm font-light leading-relaxed first-letter:uppercase">
          {content}
        </p>
      )}
    </div>
  );
};

