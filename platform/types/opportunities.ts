import { IPlatformLogo, IPaginationParams } from "@/types/common";


export type OpportunityType = "job" | "internship" | "freelance" | "hackathon" | "scholarship" | "fellowship" | "grant" | "events" | "other";
export type RewardType = "salary" | "stipend" | "prize" | "grant" | "bounty" | "other";

export interface JobDetails {
  employment_type?: "full-time" | "part-time" | "contract" | "remote" | "hybrid" | "onsite" | null;
  experience_level?: string | null;
  responsibilities: string[];
  requirements: string[];
  nice_to_have: string[];
}

export interface InternshipDetails {
  duration?: string | null;
  academic_requirement?: string | null;
  responsibilities: string[];
  requirements: string[];
}

export interface FreelanceDetails {
  project_scope: string[];
  deliverables: string[];
  timeline?: string | null;
  payment_structure?: string | null;
}

export interface HackathonDetails {
  themes: string[];
  team_size?: string | null;
  judging_criteria: string[];
}

export interface ScholarshipDetails {
  academic_level?: string | null;
  eligibility_criteria: string[];
  required_documents: string[];
  duration_of_support?: string | null;
}

export interface FellowshipDetails {
  duration?: string | null;
  focus_area?: string | null;
  selection_process: string[];
  eligibility_criteria: string[];
}

export interface GrantDetails {
  funding_purpose: string[];
  eligibility_criteria: string[];
  required_milestones: string[];
  reporting_requirements: string[];
}

export interface EventDetails {
  event_format?: "workshop" | "conference" | "webinar" | "meetup" | "bootcamp" | "other" | null;
  agenda_highlights: string[];
  start_at?: string | null;
  end_at?: string | null;
  location_type?: string | null;
}

export interface OtherDetailsData {
  key_highlights: string[];
}

export type OpportunityDetails =
  | JobDetails
  | InternshipDetails
  | FreelanceDetails
  | HackathonDetails
  | ScholarshipDetails
  | FellowshipDetails
  | GrantDetails
  | EventDetails
  | OtherDetailsData;

export interface IOpportunity {
  id: number;
  title: string;
  description?: string | null;

  company_name?: string | null;
  company_logo?: string | null;

  deadline?: string | null;

  key_skills: string[];
  technical_skills?: string[];

  opportunity_type: OpportunityType;

  location?: string | null;

  reward_amount?: number | null;
  reward_type?: RewardType | null;
  formatted_reward_amount?: string | null;
  currency?: string;

  time_commitment?: string | null;

  platform_name: string;
  view_link: string;

  exclusive?: boolean;
  is_verified?: boolean;
  is_featured?: boolean;
  active?: boolean;

  details?: OpportunityDetails | null;

  user_interaction?: "like" | "dislike" | null;
  is_bookmarked?: boolean | null;
  user_dislike_reason?: string | null;

  created_at?: string | null;
  updated_at?: string | null;
  slug?: string | null;
}


export interface ISingleOpportunity {
  id: number;
  title: string;
  description: string;

  company_name?: string | null;
  company_logo?: string | null;

  deadline?: string | null;

  key_skills: string[];
  technical_skills?: string[];

  opportunity_type: OpportunityType;

  location?: string | null;

  reward_amount?: number | null;
  reward_type?: RewardType | null;
  formatted_reward_amount?: string | null;
  currency?: string;

  time_commitment?: string | null;

  platform_name: string;
  know_more_link: string;
  view_link?: string | null;

  exclusive?: boolean;
  is_verified?: boolean;
  is_featured?: boolean;
  active?: boolean;

  details?: OpportunityDetails | null;

  user_interaction?: "like" | "dislike" | null;
  is_bookmarked?: boolean | null;
  user_dislike_reason?: string | null;
  created_at?: string | null;
  updated_at?: string | null;
  slug?: string | null;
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
