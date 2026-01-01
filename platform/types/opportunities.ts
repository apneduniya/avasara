import { IPlatformLogo, IPaginationParams } from "@/types/common";

export interface IOpportunity {
  id: number;
  created_at: string;
  updated_at: string;
  title: string;
  description: string;
  company_name: string;
  company_logo: string;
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
  currency: string;
  formatted_reward_amount: number;
  know_more_link: string;
  platform_id: string;
  exclusive: boolean;
  active: boolean;
  is_verified: boolean;
  is_featured: boolean;
  platform_logo: IPlatformLogo;
  user_interaction?: "like" | "dislike" | null;
  user_dislike_reason?: string | null;
}

export type OpportunityDeadlineFilter = "day" | "week" | "month" | "year";

export type OpportunityTypeFilter =
  | "bounties"
  | "projects"
  | "grants"
  | "events";

export interface OpportunitiesForYouParams extends IPaginationParams {
  deadline?: OpportunityDeadlineFilter;
}

export interface OpportunitiesParams extends IPaginationParams {
  deadline?: OpportunityDeadlineFilter;
  type?: OpportunityTypeFilter;
}
