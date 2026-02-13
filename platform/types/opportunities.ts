import { IPlatformLogo, IPaginationParams } from "@/types/common";

export interface IOpportunity {
  id: number;
  title: string;
  description: string;
  company_name: string;
  company_logo: string | undefined;
  platform_name: string;
  deadline: string;
  key_skills: string[];
  opportunity_type:
  | "job"
  | "internship"
  | "freelance"
  | "hackathon"
  | "scholarship"
  | "fellowship"
  | "grant"
  | "events"
  | "other";
  location: string;
  reward_amount: number;
  formatted_reward_amount: number;
  view_link: string;
  is_verified: boolean;
  is_featured: boolean;
  platform_logo: IPlatformLogo;
  user_interaction?: "like" | "dislike" | null;
  is_bookmarked?: boolean;
  user_dislike_reason?: string | null;
}

export interface ISingleOpportunity {
  id: number;
  title: string;
  description: string;
  company_name: string | null;
  company_logo: string | null;
  deadline: string;
  key_skills: string[];
  opportunity_type: "job" | "internship" | "freelance" | "hackathon" | "scholarship" | "fellowship" | "grant" | "events" | "other";
  location: string | null;
  formatted_reward_amount: string | null;
  know_more_link: string;
  platform_name: string;
  is_verified?: boolean;
  is_featured?: boolean;
  currency: string;
  reward_amount: number;
  created_at: string;
  updated_at: string;
}

export type OpportunityDeadlineFilter = "day" | "week" | "month" | "year";

export type OpportunityTypeFilter =
  | "bounties"
  | "projects"
  | "grants"
  | "events";

export interface OpportunitiesForYouParams extends IPaginationParams {
  deadline?: OpportunityDeadlineFilter;
  type?: OpportunityTypeFilter;
}

export interface OpportunitiesParams extends IPaginationParams {
  q?: string;
  location?: string;
  remote?: boolean;
  min_reward?: number;
  max_reward?: number;
  skills?: string[];
  deadline?: OpportunityDeadlineFilter;
  expired?: boolean;
  sort?: string;
  direction?: "ASC" | "DESC";
  currency?: string;
  type?: OpportunityTypeFilter;
}
