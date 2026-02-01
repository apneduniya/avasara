import { ISingleOpportunity } from "@/types/opportunities";
import truncateString from "@/utils/truncate-string";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import Link from "next/link";
import posthog from "posthog-js";
import { trackGA4Event } from "@/lib/analytics";
import { ArrowUpIcon, CalendarIcon, MapPin, Share2Icon } from "lucide-react";
import formatDeadline from "@/utils/format-deadline";
import { toast } from "sonner";
import { differenceInCalendarDays } from "date-fns";
import { cn } from "@/lib/utils";


interface OpportunitySectionProps {
  opportunity: ISingleOpportunity;
  url: string;
}

export default function OpportunitySection({ opportunity, url }: OpportunitySectionProps) {
  if (!opportunity) return null;

  const handleViewClick = () => {
    // Track in PostHog (product analytics)
    posthog.capture("opportunity_viewed", {
      opportunity_id: opportunity.id,
      opportunity_title: opportunity.title,
      company_name: opportunity.company_name,
      opportunity_type: opportunity.opportunity_type,
      reward_amount: opportunity.formatted_reward_amount,
    });

    // Track GA4 opportunity_click event (business conversion)
    trackGA4Event("opportunity_click", {
      opportunity_id: opportunity.id.toString(),
      opportunity_type: opportunity.opportunity_type,
      link_url: opportunity.know_more_link,
      link_text: "View",
    });
  };

  const handleShareClick = () => {
    navigator.clipboard.writeText(url);
    toast.success("Link copied to clipboard");

    // Track
    posthog.capture("opportunity_shared", {
      opportunity_id: opportunity.id,
      opportunity_title: opportunity.title,
      company_name: opportunity.company_name,
      opportunity_type: opportunity.opportunity_type,
      reward_amount: opportunity.formatted_reward_amount,
    });
    trackGA4Event("opportunity_shared", {
      opportunity_id: opportunity.id.toString(),
      opportunity_type: opportunity.opportunity_type,
      link_url: url,
      link_text: "Share",
    });
  };

  return (
    <>
      <section id="opportunity-section" className="w-full px-4 md:px-15 py-7 flex flex-col gap-7">
        {/** Header */}
        <div className="flex gap-7 items-center justify-between">
          <div className="flex gap-7">
            <div>
              <Avatar className="w-14 h-14 md:w-16 md:h-16 rounded select-none">
                <AvatarImage
                  src={opportunity.company_logo || undefined}
                  alt={opportunity.company_name || ""}
                />
                <AvatarFallback className="rounded">
                  {truncateString(opportunity.company_name, 2)}
                </AvatarFallback>
              </Avatar>
            </div>
            <div className="flex flex-col gap-2.5">
              <h1 className="text-lg md:text-xl font-medium">{opportunity.title}</h1>
              <span className="text-xs font-light">By {opportunity.company_name || "[Redacted]"}</span>
            </div>
          </div>

        </div>
        <hr className="w-full border-slate-200" />
        {/** Body */}
        <div className="flex flex-col lg:flex-row gap-7 lg:gap-16 items-center lg:items-start justify-between">
          {/** Description */}
          <div className="flex flex-col gap-2 lg:gap-5">
            <h2 className="text-sm text-slate-500 font-normal">Description</h2>
            <p className="text-sm font-light">
              {opportunity.description}
            </p>
          </div>
          {/** Details */}
          <div className="w-full max-w-98 p-6 flex flex-col gap-4 rounded-3xl border border-[#1B1B1B]/[10.2%]">
            <h2 className="sr-only">Opportunity Details</h2>
            {opportunity.formatted_reward_amount && <span className="text-2xl text-green-600">{opportunity.formatted_reward_amount}</span>}
            <OtherDetails
              opportunityType={opportunity.opportunity_type}
              deadline={opportunity.deadline}
              location={opportunity.location || ""}
            />
            <div className="flex flex-col lg:flex-row gap-3 lg:gap-7 items-center">
              <Link
                href={opportunity.know_more_link}
                target="_blank"
                onClick={handleViewClick}
                className="w-full"
              >
                <button className="w-full justify-center bg-blue-primary text-white px-6 py-2.5 rounded flex items-center gap-3 cursor-pointer hover:bg-blue-primary/90 transition-colors border border-blue-primary">
                  <span className="text-xs md:text-sm">View</span>
                  <ArrowUpIcon className="w-3.5 h-3.5 md:w-4 md:h-4 rotate-45" />
                </button>
              </Link>
              <button className="w-full px-6 py-2.5 flex gap-3 justify-center items-center border border-slate-200 cursor-pointer hover:bg-slate-100 transition-colors rounded" onClick={handleShareClick}>
                <Share2Icon className="w-3.5 h-3.5 text-slate-500" />
                <span className="text-xs md:text-sm text-slate-500">Share</span>
              </button>
            </div>
          </div>
        </div>
      </section>
    </>
  );
}


function OtherDetails({
  opportunityType,
  deadline,
  location,
}: {
  opportunityType: string;
  deadline: string;
  location: string;
}) {

  const isDeadlineLessThan7Days = differenceInCalendarDays(new Date(deadline), new Date()) < 7;
  return (
    <>
      <div className="flex flex-row items-center justify-between flex-wrap gap-4 lg:gap-0">
        <span className="font-light text-sm capitalize">{opportunityType}</span>
        <div className="flex gap-1 items-center">
          <CalendarIcon className={cn("w-3.5 h-3.5", isDeadlineLessThan7Days ? "text-[#741307]" : "text-black")} />
          <span className={cn("font-light text-sm text-black", isDeadlineLessThan7Days && "text-[#741307]")}>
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
