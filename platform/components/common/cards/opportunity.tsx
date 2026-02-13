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
  BookmarkIcon,
  Share2Icon,
} from "lucide-react";
import Link from "next/link";
import truncateString from "@/utils/truncate-string";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import useMediaQuery from "@/hooks/use-media-query";
import { cn } from "@/lib/utils";
import posthog from "posthog-js";
import { useState, useEffect } from "react";
import { toast } from "sonner";
import { OpportunitiesService } from "@/services/opportunities";
import { useAuth } from "@/hooks/use-auth";
import { trackGA4Event } from "@/lib/analytics";
import DislikeDialog, { DislikeReason } from "@/components/common/dialog/dislike";
import styles from "@/styles/confetti.module.css";
import { useQueryClient } from "@tanstack/react-query";
import { opportunitiesKeys } from "@/hooks/use-opportunities";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { ShareDialog } from "@/components/common/dialog/share";


export function OpportunityCardSkeleton() {
  return (
    <div className="w-full p-4 md:pr-10 pb-6 pl-0 flex gap-4 md:gap-6 border-b border-slate-200">
      {/* Left Side - Avatar */}
      <div className="w-14 h-14 md:w-16 md:h-16 rounded bg-slate-200 animate-pulse flex-shrink-0" />

      {/* Middle Section */}
      <div className="flex flex-col justify-between gap-3 md:gap-7 flex-1 min-w-0">
        {/* Title and Description */}
        <div className="flex flex-col gap-2.5">
          <div className="h-5 md:h-6 bg-slate-200 rounded animate-pulse max-w-lg lg:max-w-2xl" />
          <div className="h-4 md:h-5 bg-slate-200 rounded animate-pulse max-w-2xl" />
          <div className="h-4 md:h-5 bg-slate-200 rounded animate-pulse max-w-xl" />
        </div>

        {/* Bottom Section */}
        <div className="flex flex-col-reverse md:flex-row gap-3 md:gap-7 md:items-center">
          {/* View Button */}
          <div className="flex flex-row justify-between md:justify-start">
            <div className="h-9 w-20 md:w-24 bg-slate-200 rounded-2xl animate-pulse" />
            {/* Mobile Like/Dislike buttons */}
            <div className="flex flex-row gap-1 md:hidden">
              <div className="h-8 w-20 bg-slate-200 rounded-2xl animate-pulse" />
            </div>
          </div>

          {/* Other Details */}
          <div className="flex flex-row items-center gap-2 flex-wrap">
            <div className="h-4 w-16 bg-slate-200 rounded animate-pulse md:hidden" />
            <div className="h-0.5 w-0.5 bg-slate-300 rounded-full md:hidden" />
            <div className="h-4 w-20 bg-slate-200 rounded animate-pulse" />
            <div className="h-0.5 w-0.5 bg-slate-300 rounded-full" />
            <div className="h-4 w-16 bg-slate-200 rounded animate-pulse" />
            <div className="h-0.5 w-0.5 bg-slate-300 rounded-full" />
            <div className="h-4 w-20 bg-slate-200 rounded animate-pulse" />
            <div className="h-0.5 w-0.5 bg-slate-300 rounded-full" />
            <div className="h-4 w-24 bg-slate-200 rounded animate-pulse" />
          </div>
        </div>
      </div>

      {/* Right Side - Desktop Only */}
      <div className="hidden md:flex flex-col justify-between items-end gap-2 flex-shrink-0">
        <div className="h-6 w-24 bg-slate-200 rounded animate-pulse" />
        <div className="h-8 w-20 bg-slate-200 rounded-2xl animate-pulse" />
      </div>
    </div>
  );
}

export function MiniOpportunityCardSkeleton({
  variant = "deadline",
}: {
  variant?: "deadline" | "bookmarked";
}) {
  const isBookmarked = variant === "bookmarked";
  return (
    <div
      className={cn(
        "w-full flex flex-row items-center gap-4 border border-[#1B1B1B]/[10.2%] rounded-4xl p-6",
        // isBookmarked ? "bg-[#C6D8FF]" : "bg-[#FEEEEC]",
      )}
    >
      {/* Avatar */}
      <div className="w-14 h-14 rounded bg-slate-200 animate-pulse flex-shrink-0" />

      {/* Content */}
      <div className="w-full flex flex-col gap-2.5">
        {/* Title */}
        <div className="h-4 w-full max-w-xs bg-slate-200 rounded animate-pulse" />

        {/* Details Row */}
        <div className="flex flex-row items-center gap-2">
          <div className="h-3 w-3 bg-slate-200 rounded animate-pulse" />
          <div className="h-3 w-16 bg-slate-200 rounded animate-pulse" />
          <div className="h-0.5 w-0.5 bg-slate-300 rounded-full" />
          <div className="h-3 w-12 bg-slate-200 rounded animate-pulse" />
          <div className="h-0.5 w-0.5 bg-slate-300 rounded-full" />
          <div className="h-3 w-3 bg-slate-200 rounded animate-pulse" />
          <div className="h-3 w-20 bg-slate-200 rounded animate-pulse" />
        </div>
      </div>
    </div>
  );
}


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
    // Track in PostHog (product analytics)
    posthog.capture("opportunity_viewed", {
      opportunity_id: opportunity.id,
      opportunity_title: opportunity.title,
      company_name: opportunity.company_name,
      opportunity_type: opportunity.opportunity_type,
      reward_amount: opportunity.formatted_reward_amount,
    });

    // Track external redirect intent
    posthog.capture("opportunity_external_redirect", {
      opportunity_id: opportunity.id,
      opportunity_title: opportunity.title,
      url: opportunity.view_link
    });

    // Track GA4 opportunity_click event (business conversion)
    trackGA4Event("opportunity_click", {
      opportunity_id: opportunity.id.toString(),
      opportunity_type: opportunity.opportunity_type,
      link_url: `${opportunity.view_link}?redirect=true`,
      link_text: "View",
    });
  };

  return (
    <>
      <div className="w-full p-4 xl:pr-10 pb-6 pl-0 flex gap-4 md:gap-6 border-b border-slate-200">
        {/** Left Side */}
        <div>
          <Avatar className="w-14 h-14 md:w-16 md:h-16 rounded select-none">
            <AvatarImage
              src={opportunity.company_logo || undefined}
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
                href={`${opportunity.view_link}?redirect=true`}
                target="_blank"
                onClick={handleViewClick}
              >
                <button className="bg-blue-primary text-white px-7 py-2.5 rounded-2xl flex items-center gap-1 cursor-pointer hover:bg-blue-primary/90 transition-colors">
                  <span className="text-xs md:text-sm">View</span>
                  <ArrowUpIcon className="w-3 h-3 md:w-4 md:h-4 rotate-45" />
                </button>
              </Link>
              {isMobile && (
                <div className="flex flex-row gap-1 items-center">
                  <ThreeDotsMenu opportunity={opportunity} />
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
            <div className="w-fit flex flex-row gap-1 items-center">
              <ThreeDotsMenu opportunity={opportunity} />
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
        {
          companyName && (
            <>
              <span className="font-light text-xs capitalize">{companyName}</span>
              <div className="h-0.5 w-0.5 bg-black rounded-full"></div>
            </>
          )
        }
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

function ThreeDotsMenu({ opportunity }: { opportunity: IOpportunity }) {
  const [isLoading, setIsLoading] = useState(false);
  const [isBookmarked, setIsBookmarked] = useState(
    !!opportunity.is_bookmarked
  );
  const opportunitiesService = new OpportunitiesService();
  const queryClient = useQueryClient();

  useEffect(() => {
    setIsBookmarked(!!opportunity.is_bookmarked);
  }, [opportunity.is_bookmarked]);

  const handleBookmark = async () => {
    if (isLoading) return;
    setIsLoading(true);

    try {
      const response = await opportunitiesService.bookmarkOpportunity(
        opportunity.id.toString()
      );

      if (response.success) {
        const newInteraction = response.data?.interaction || null;
        const bookmarked = newInteraction === "bookmark";
        setIsBookmarked(bookmarked);

        if (bookmarked) {
          posthog.capture("opportunity_bookmarked", {
            opportunity_id: opportunity.id,
            opportunity_title: opportunity.title,
          });
          toast.success("Opportunity bookmarked!");
        } else {
          posthog.capture("opportunity_bookmark_removed", {
            opportunity_id: opportunity.id,
            opportunity_title: opportunity.title,
          });
          toast.info("Bookmark removed");
        }

        // Refresh bookmarked opportunities lists
        queryClient.invalidateQueries({
          queryKey: [...opportunitiesKeys.all, "bookmarked"],
        });
        // Also invalidate for-you etc to update the UI state of this card
        queryClient.invalidateQueries({ queryKey: opportunitiesKeys.all });
      } else {
        toast.error(response.error || "Failed to bookmark opportunity");
      }
    } catch (error) {
      toast.error("Failed to bookmark opportunity. Please try again.");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <button className="cursor-pointer p-2 rounded-full h-8 w-8 bg-[#F0F0F0] flex items-center justify-center hover:bg-[#E0E0E0] transition-colors outline-none">
          <EllipsisVerticalIcon className="w-4 h-4 text-black rotate-90" />
        </button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-40 bg-white">
        <DropdownMenuItem
          onClick={handleBookmark}
          disabled={isLoading}
          className="cursor-pointer"
        >
          <BookmarkIcon
            className={cn("w-4 h-4 mr-2", isBookmarked && "fill-current")}
          />
          <span>{isBookmarked ? "Bookmarked" : "Bookmark"}</span>
        </DropdownMenuItem>
        <ShareDialog
          url={opportunity.view_link}
          opportunity={opportunity}
          trigger={
            <DropdownMenuItem onSelect={(e) => e.preventDefault()} className="cursor-pointer">
              <Share2Icon className="w-4 h-4 mr-2" />
              <span>Share</span>
            </DropdownMenuItem>
          }
        />
      </DropdownMenuContent>
    </DropdownMenu>
  );
}

function LikeDislikeButtons({ opportunity }: { opportunity: IOpportunity }) {
  const [currentInteraction, setCurrentInteraction] = useState<"like" | "dislike" | null>(
    opportunity.user_interaction || null
  );
  const [isLoading, setIsLoading] = useState(false);
  const [isAnimating, setIsAnimating] = useState(false);
  const [isDislikeDialogOpen, setIsDislikeDialogOpen] = useState(false);
  const opportunitiesService = new OpportunitiesService();
  const queryClient = useQueryClient();

  const isLiked = currentInteraction === "like";
  const isDisliked = currentInteraction === "dislike";

  // Sync with opportunity prop changes
  useEffect(() => {
    setCurrentInteraction(opportunity.user_interaction || null);
  }, [opportunity.user_interaction]);

  const handleLike = async () => {
    if (isLoading) return;

    // Trigger confetti animation if liking (not unliking)
    if (!isLiked) {
      setIsAnimating(true);
      setTimeout(() => setIsAnimating(false), 1200);
    }

    setIsLoading(true);

    try {
      // Call backend API
      const response = await opportunitiesService.likeOpportunity(opportunity.id.toString());

      if (response.success) {
        const newInteraction = response.data?.interaction || null;
        setCurrentInteraction((prev) =>
          prev === newInteraction ? null : (newInteraction as "like" | "dislike" | null)
        );

        // Track in PostHog for analytics
        if (newInteraction === "like") {
          posthog.capture("opportunity_liked", {
            opportunity_id: opportunity.id,
            opportunity_title: opportunity.title,
            company_name: opportunity.company_name,
            opportunity_type: opportunity.opportunity_type,
          });
          // toast.success("You liked this opportunity!");
        } else {
          posthog.capture("opportunity_like_removed", {
            opportunity_id: opportunity.id,
            opportunity_title: opportunity.title,
            company_name: opportunity.company_name,
            opportunity_type: opportunity.opportunity_type,
          });
          // toast.info("Like removed");
        }
      } else {
        toast.error(response.error || "Failed to like opportunity");
      }
    } catch (error) {
      toast.error("Failed to like opportunity. Please try again.");
    } finally {
      setIsLoading(false);
    }
  };

  const handleDislikeClick = async () => {
    if (isLoading) return;

    // If already disliked, toggle off directly without dialog
    if (currentInteraction === "dislike") {
      setIsLoading(true);
      try {
        // Call backend API with existing reason to toggle off
        const response = await opportunitiesService.dislikeOpportunity(
          opportunity.id.toString(),
          opportunity.user_dislike_reason || "spam_irrelevant", // Use existing reason or default
          undefined
        );

        if (response.success) {
          const newInteraction = response.data?.interaction || null;
          setCurrentInteraction((prev) =>
            prev === newInteraction ? null : (newInteraction as "like" | "dislike" | null)
          );

          posthog.capture("opportunity_dislike_removed", {
            opportunity_id: opportunity.id,
            opportunity_title: opportunity.title,
            company_name: opportunity.company_name,
            opportunity_type: opportunity.opportunity_type,
            previous_dislike_reason: opportunity.user_dislike_reason,
          });
        } else {
          toast.error(response.error || "Failed to remove dislike");
        }
      } catch (error) {
        toast.error("Failed to remove dislike. Please try again.");
      } finally {
        setIsLoading(false);
      }
    } else {
      // Not disliked yet - open dialog to get reason
      setIsDislikeDialogOpen(true);
    }
  };

  const handleDislikeConfirm = async (reason: DislikeReason, feedbackText?: string) => {
    if (isLoading) return;

    setIsLoading(true);
    setIsDislikeDialogOpen(false);

    try {
      // Call backend API with reason and feedback
      const response = await opportunitiesService.dislikeOpportunity(
        opportunity.id.toString(),
        reason,
        feedbackText
      );

      if (response.success) {
        const newInteraction = response.data?.interaction || null;
        setCurrentInteraction((prev) =>
          prev === newInteraction ? null : (newInteraction as "like" | "dislike" | null)
        );

        // Track in PostHog for analytics
        if (newInteraction === "dislike") {
          posthog.capture("opportunity_disliked", {
            opportunity_id: opportunity.id,
            opportunity_title: opportunity.title,
            company_name: opportunity.company_name,
            opportunity_type: opportunity.opportunity_type,
            dislike_reason: reason,
            has_feedback_text: !!feedbackText,
          });
          // toast.info("We will consider your feedback :)");
        } else {
          posthog.capture("opportunity_dislike_removed", {
            opportunity_id: opportunity.id,
            opportunity_title: opportunity.title,
            company_name: opportunity.company_name,
            opportunity_type: opportunity.opportunity_type,
            previous_dislike_reason: reason,
          });
          // toast.info("Dislike removed");
        }

        // Refresh opportunities lists
        queryClient.invalidateQueries({ queryKey: opportunitiesKeys.all });
      } else {
        toast.error(response.error || "Failed to record feedback");
      }
    } catch (error) {
      toast.error("Failed to record feedback. Please try again.");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <>
      <div
        onClick={handleDislikeClick}
        className={cn(
          "flex flex-row items-center gap-3.5 pl-3.5 rounded-2xl transition-colors cursor-pointer relative z-10",
          isLoading && "opacity-50 cursor-not-allowed",
          isDisliked
            ? "bg-red-100 hover:bg-red-200 has-[button:hover]:bg-red-100"
            : "bg-[#F0F0F0] hover:bg-[#E0E0E0] has-[button:hover]:bg-[#F0F0F0]"
        )}
      >
        <div
          className={cn(
            "transition-colors",
            isDisliked && "text-red-600"
          )}
        >
          <ThumbsDownIcon className="w-4 h-4" />
        </div>
        <button
          onClick={(e) => {
            e.stopPropagation();
            handleLike();
          }}
          disabled={isLoading}
          className={cn(
            "cursor-pointer p-2 rounded-full h-8 w-8 flex items-center justify-center transition-colors active:scale-95 relative z-20 disabled:opacity-50 disabled:cursor-not-allowed",
            isLiked
              ? "bg-blue-primary text-white hover:bg-blue-primary/90"
              : "bg-black text-white hover:bg-black/90",
            styles.confettiButton,
            isAnimating && styles.animate
          )}
        >
          <ThumbsUpIcon className="w-4 h-4" />
        </button>
      </div>
      <DislikeDialog
        open={isDislikeDialogOpen}
        onOpenChange={setIsDislikeDialogOpen}
        onConfirm={handleDislikeConfirm}
      />
    </>
  );
}

export function MiniOpportunityCard({
  opportunity,
  variant = "deadline",
}: {
  opportunity: IOpportunity;
  variant?: "deadline" | "bookmarked";
}) {
  const handleMiniCardClick = () => {
    // Track GA4 opportunity_click event (business conversion)
    trackGA4Event("opportunity_click", {
      opportunity_id: opportunity.id.toString(),
      opportunity_type: opportunity.opportunity_type,
      link_url: `${opportunity.view_link}?redirect=true`,
      link_text: "View",
    });
  };

  const isBookmarkedVariant = variant === "bookmarked";

  return (
    <>
      <Link
        href={`${opportunity.view_link}?redirect=true`}
        target="_blank"
        onClick={handleMiniCardClick}
      >
        <button
          className={cn(
            "w-full cursor-pointer flex flex-row items-center gap-4 border border-[#1B1B1B]/[10.2%] rounded-4xl p-6",
            isBookmarkedVariant ? "bg-[#C6D8FF]" : "bg-[#FEEEEC]"
          )}
        >
          <Avatar className="w-14 h-14 rounded select-none">
            <AvatarImage
              src={opportunity.company_logo || undefined}
              alt={opportunity.company_name}
            />
            <AvatarFallback className="rounded">
              {truncateString(opportunity.company_name, 2)}
            </AvatarFallback>
          </Avatar>
          <div className="w-full flex flex-col gap-2.5">
            <h1 className="text-sm text-black text-left">
              {truncateString(removeEmojis(opportunity.title), 32)}
            </h1>
            <div className="flex flex-row items-center gap-2">
              <div className="flex flex-row items-center gap-1">
                <CalendarIcon
                  className={cn(
                    "w-2.5 h-2.5",
                    isBookmarkedVariant ? "text-black" : "text-[#741307]"
                  )}
                />
                <span
                  className={cn(
                    "text-xs",
                    isBookmarkedVariant ? "text-black font-light" : "text-[#741307]"
                  )}
                >
                  {formatDeadline(opportunity.deadline)}
                </span>
              </div>
              <div className="h-0.5 w-0.5 bg-black rounded-full"></div>
              <span className="font-light text-xs capitalize">
                {opportunity.opportunity_type}
              </span>
              <div className="h-0.5 w-0.5 bg-black rounded-full"></div>
              <div className="flex flex-row items-center gap-1">
                <MapPin className="w-2.5 h-2.5 text-black" />
                <span className="font-light text-xs text-black capitalize">
                  {truncateString(
                    opportunity.location || "No location specified",
                    15,
                  )}
                </span>
              </div>
            </div>
          </div>
        </button>
      </Link>
    </>
  );
}
