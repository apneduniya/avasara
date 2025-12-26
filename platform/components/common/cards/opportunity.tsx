"use client";

import { IOpportunity } from "@/types/opportunities";
import removeEmojis from "@/utils/remove-emojis";
import formatDeadline from "@/utils/format-deadline";
import { formatCurrencyString } from "@/utils/format-number";
import {
  MapPin,
  CalendarIcon,
  ThumbsUpIcon,
  ThumbsDownIcon,
  ArrowUpIcon,
  EllipsisVerticalIcon,
} from "lucide-react";
import Link from "next/link";
import truncateString from "@/utils/truncate-string";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import useMediaQuery from "@/hooks/use-media-query";
import { cn } from "@/lib/utils";
import posthog from "posthog-js";
import { useState } from "react";
import { toast } from "sonner";
import { OpportunitiesService } from "@/services/opportunities";
import { useAuth } from "@/hooks/use-auth";


export default function OpportunityCard({
  opportunity,
}: {
  opportunity: IOpportunity;
}) {
  const isMobile = useMediaQuery("(max-width: 768px)");
  const isTablet = useMediaQuery("(max-width: 1024px)");
  const isSmallLaptop = useMediaQuery("(max-width: 1280px)");
  const { user } = useAuth();
  const currency = user?.preferred_currency || "usd";

  const rewardValue = opportunity.formatted_reward_amount ?? opportunity.reward_amount;
  const formattedReward = formatCurrencyString(
    rewardValue,
    currency,
  );

  const handleViewClick = () => {
    posthog.capture("opportunity_viewed", {
      opportunity_id: opportunity.id,
      opportunity_title: opportunity.title,
      company_name: opportunity.company_name,
      opportunity_type: opportunity.opportunity_type,
      reward_amount: opportunity.formatted_reward_amount,
    });
  };

  return (
    <>
      <div className="w-full p-4 md:pr-10 pb-6 flex gap-4 md:gap-6 border-b border-slate-200">
        {/** Left Side */}
        <div>
          <Avatar className="w-14 h-14 md:w-16 md:h-16 rounded select-none">
            <AvatarImage
              src={opportunity.company_logo}
              alt={opportunity.company_name}
            />
            <AvatarFallback className="rounded">
              {truncateString(opportunity.company_name, 2)}
            </AvatarFallback>
          </Avatar>
        </div>
        {/** Middle Side */}
        <div className="flex flex-col justify-between gap-3 md:gap-7">
          {/** Title and Description */}
          <div className="flex flex-col gap-2.5">
            <h2 className="font-medium text-base md:text-xl text-black line-clamp-2 max-w-lg lg:max-w-2xl">
              {removeEmojis(opportunity.title)}
            </h2>
            <p className="font-light text-xs md:text-sm text-black max-w-2xl">
              {opportunity.description}
            </p>
          </div>
          <div
            className={cn(
              "flex",
              isMobile
                ? "flex-col-reverse gap-3"
                : "flex-row gap-7 items-center",
            )}
          >
            {/** View Button */}
            <div
              className={cn(isMobile && "w-full flex flex-row justify-between")}
            >
              <Link
                href={opportunity.know_more_link}
                target="_blank"
                rel="noopener noreferrer"
                onClick={handleViewClick}
              >
                <button className="bg-blue-primary text-white px-7 py-2.5 rounded-2xl flex items-center gap-1 cursor-pointer hover:bg-blue-primary/90 transition-colors">
                  <span className="text-xs md:text-sm">View</span>
                  <ArrowUpIcon className="w-3 h-3 md:w-4 md:h-4 rotate-45" />
                </button>
              </Link>
              {isMobile && (
                <div className="flex flex-row gap-1">
                  {/* <ThreeDotsMenu /> */}
                  <LikeDislikeButtons opportunity={opportunity} />
                </div>
              )}
            </div>
            {/** Other Details */}
            <OtherDetails
              formattedRewardAmount={isMobile ? formattedReward : undefined}
              companyName={opportunity.company_name}
              opportunityType={opportunity.opportunity_type}
              deadline={opportunity.deadline}
              location={opportunity.location || "No location specified"}
            />
          </div>
        </div>

        {/** Right Side */}
        {!isMobile && (
          <div className="w-fit flex-1 flex flex-col justify-between items-end">
            <span className="text-base md:text-xl text-green-600 whitespace-nowrap">
              {formattedReward}
            </span>
            <div className="w-fit flex flex-row gap-1">
              {/* <ThreeDotsMenu /> */}
              <LikeDislikeButtons opportunity={opportunity} />
            </div>
          </div>
        )}
      </div>
    </>
  );
}

function OtherDetails({
  formattedRewardAmount,
  companyName,
  opportunityType,
  deadline,
  location,
}: {
  formattedRewardAmount?: string;
  companyName: string;
  opportunityType: string;
  deadline: string;
  location: string;
}) {
  return (
    <>
      <div className="flex flex-row items-center gap-2 flex-wrap">
        {formattedRewardAmount && (
          <>
            <div className="flex gap-1 items-center">
              <span className="font-base text-sm text-green-600">
                {formattedRewardAmount}
              </span>
            </div>
            <div className="h-0.5 w-0.5 bg-black rounded-full"></div>
          </>
        )}
        <span className="font-light text-xs capitalize">{companyName}</span>
        <div className="h-0.5 w-0.5 bg-black rounded-full"></div>
        <span className="font-light text-xs capitalize">{opportunityType}</span>
        <div className="h-0.5 w-0.5 bg-black rounded-full"></div>
        <div className="flex gap-1 items-center">
          <CalendarIcon className="w-3 h-3 text-black" />
          <span className="font-light text-xs text-black">
            {formatDeadline(deadline)}
          </span>
        </div>
        <div className="h-0.5 w-0.5 bg-black rounded-full"></div>
        <div className="flex gap-1 items-center">
          <MapPin className="w-3 h-3 text-black" />
          <span className="font-light text-xs text-black capitalize">
            {location}
          </span>
        </div>
      </div>
    </>
  );
}

function ThreeDotsMenu() {
  return (
    <>
      <button className="cursor-pointer p-2 rounded-full h-8 w-8 bg-[#F0F0F0] flex items-center justify-center hover:bg-[#E0E0E0] transition-colors">
        <EllipsisVerticalIcon className="w-4 h-4 text-black rotate-90" />
      </button>
    </>
  );
}

function LikeDislikeButtons({ opportunity }: { opportunity: IOpportunity }) {
  const [hasInteracted, setHasInteracted] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const opportunitiesService = new OpportunitiesService();

  const handleLike = async () => {
    if (hasInteracted || isLoading) return;
    
    setHasInteracted(true);
    setIsLoading(true);

    try {
      // Call backend API
      const response = await opportunitiesService.likeOpportunity(opportunity.id.toString());
      
      if (response.success) {
        // Track in PostHog for analytics
        posthog.capture("opportunity_liked", {
          opportunity_id: opportunity.id,
          opportunity_title: opportunity.title,
          company_name: opportunity.company_name,
          opportunity_type: opportunity.opportunity_type,
        });

        toast.success("You liked this opportunity!");
      } else {
        toast.error(response.error || "Failed to like opportunity");
        setHasInteracted(false); // Allow retry on error
      }
    } catch (error) {
      toast.error("Failed to like opportunity. Please try again.");
      setHasInteracted(false); // Allow retry on error
    } finally {
      setIsLoading(false);
    }
  };

  const handleDislike = async () => {
    if (hasInteracted || isLoading) return;
    
    setHasInteracted(true);
    setIsLoading(true);

    try {
      // Call backend API
      const response = await opportunitiesService.dislikeOpportunity(opportunity.id.toString());
      
      if (response.success) {
        // Track in PostHog for analytics
        posthog.capture("opportunity_disliked", {
          opportunity_id: opportunity.id,
          opportunity_title: opportunity.title,
          company_name: opportunity.company_name,
          opportunity_type: opportunity.opportunity_type,
        });

        toast.info("We will consider your feedback :)");
      } else {
        toast.error(response.error || "Failed to record feedback");
        setHasInteracted(false); // Allow retry on error
      }
    } catch (error) {
      toast.error("Failed to record feedback. Please try again.");
      setHasInteracted(false); // Allow retry on error
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <>
      <div className="flex flex-row items-center gap-3.5 pl-3.5 bg-[#F0F0F0] rounded-2xl hover:bg-[#E0E0E0] transition-colors cursor-pointer relative z-10 [&:has(button:hover)]:bg-[#F0F0F0]">
        <button
          onClick={handleDislike}
          disabled={hasInteracted || isLoading}
          className="cursor-pointer relative z-10 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          <ThumbsDownIcon className="w-4 h-4 text-black disabled:text-gray-300" />
        </button>
        <button
          onClick={handleLike}
          disabled={hasInteracted || isLoading}
          className="cursor-pointer p-2 rounded-full h-8 w-8 bg-black text-white flex items-center justify-center hover:bg-black/90 transition-colors active:scale-95 relative z-20 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          <ThumbsUpIcon className="w-4 h-4 text-white disabled:text-gray-300" />
        </button>
      </div>
    </>
  );
}

export function MiniOpportunityCard({
  opportunity,
}: {
  opportunity: IOpportunity;
}) {
  return (
    <>
      <Link
        href={opportunity.know_more_link}
        target="_blank"
        rel="noopener noreferrer"
      >
        <button className="w-full cursor-pointer">
          <div className="w-full bg-[#FEEEEC] border border-[#1B1B1B]/[10.2%] rounded-4xl p-6 flex flex-col items-start gap-2.5">
            <h1 className="text-sm text-black">
              {truncateString(removeEmojis(opportunity.title), 45)}
            </h1>
            <div className="flex flex-row items-center gap-2">
              <CalendarIcon className="w-2.5 h-2.5 text-[#741307]" />
              <span className="text-xs text-[#741307]">
                {formatDeadline(opportunity.deadline)}
              </span>
              <div className="h-0.5 w-0.5 bg-black rounded-full"></div>
              <span className="font-light text-xs capitalize">
                {opportunity.opportunity_type}
              </span>
              <div className="h-0.5 w-0.5 bg-black rounded-full"></div>
              <MapPin className="w-2.5 h-2.5 text-black" />
              <span className="font-light text-xs text-black capitalize">
                {truncateString(
                  opportunity.location || "No location specified",
                  15,
                )}
              </span>
            </div>
          </div>
        </button>
      </Link>
    </>
  );
}
