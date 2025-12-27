// User profile types based on actual API response
export interface BackendUserProfile {
  id: number;
  created_at: string;
  updated_at: string;
  user_id: string;
  full_name: string;
  email: string;
  city?: string | null;
  country?: string | null;
  professional_status:
    | "student"
    | "professional"
    | "freelancer"
    | "entrepreneur"
    | "other";
  years_of_experience?: number | null;
  key_skills: string[];
  language?: string | null;
  linkedin_url?: string | null;
  twitter_url?: string | null;
  portfolio_link?: string | null;
  additional_information?: string | null;
  opportunity_delivery_channel: {
    is_telegram: boolean;
    is_mail: boolean;
    telegram_username?: string;
    telegram_chat_id?: number | null;
  };
  preferred_currency?: string;
  status: "active" | "inactive" | "suspended";
  onboarding_status: boolean;
}

// Merged user profile (better-auth session + backend profile)
export interface UserProfile {
  // From better-auth session
  id: string;
  name: string;
  email: string;
  image?: string | null;
  emailVerified: boolean;
  createdAt: Date;
  updatedAt: Date;

  // From backend API response
  user_id: string;
  full_name: string;
  location?: string | null;
  professional_status:
    | "student"
    | "professional"
    | "freelancer"
    | "entrepreneur"
    | "other";
  years_of_experience?: number | null;
  city?: string | null;
  country?: string | null;
  key_skills: string[];
  language?: string | null;
  linkedin_url?: string | null;
  twitter_url?: string | null;
  portfolio_link?: string | null;
  additional_information?: string | null;
  opportunity_delivery_channel: {
    is_telegram: boolean;
    is_mail: boolean;
    telegram_username?: string;
    telegram_chat_id?: number | null;
  };
  preferred_currency?: string;
  status: "active" | "inactive" | "suspended";
  onboarding_status: boolean;
}
