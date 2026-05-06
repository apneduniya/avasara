// User profile types based on actual API response
export interface DevelopersProfile {
  github_url?: string | null;
}

export interface DesignersProfile {
  dribbble_url?: string | null;
  behance_url?: string | null;
}

export interface VideoEditorsProfile {
  youtube_url?: string | null;
}

export interface OpportunityDeliveryChannel {
  preferred_channel?: "telegram" | "whatsapp" | "poke" | null;
  is_telegram?: boolean;
  telegram_username?: string | null;
  telegram_chat_id?: number | null;
  is_whatsapp?: boolean;
  whatsapp_phone_number?: string | null;
  whatsapp_verified?: boolean;
  is_poke?: boolean;
  poke_key_hint?: string | null;
  is_email?: boolean;
  has_delivery_channel_connected_before?: boolean;
}

export interface BackendUserProfile {
  id?: number | null;
  created_at?: string | null;
  updated_at?: string | null;
  user_id: string;
  full_name: string;
  email: string;
  city?: string | null;
  country?: string | null;
  latitude?: string | null;
  longitude?: string | null;
  current_city?: string | null;
  current_country?: string | null;
  current_latitude?: string | null;
  current_longitude?: string | null;
  last_location_update_at?: string | null;
  professional_status: "student" | "employed" | "freelancer" | "intern" | "indie hacker" | "other";
  years_of_experience?: number | null;
  key_skills: string[];
  technical_skills: string[];
  language?: string | null;
  linkedin_url?: string | null;
  twitter_url?: string | null;
  portfolio_link?: string | null;
  additional_information?: DevelopersProfile | DesignersProfile | VideoEditorsProfile | null;
  opportunity_delivery_channel?: OpportunityDeliveryChannel | null;
  invited_by_user_id?: string | null;
  preferred_currency?: string;
  status?: "active" | "inactive";
  onboarding_completed?: boolean;
  onboarding_completed_at?: string | null;
  notifications_paused?: boolean;
  notification_frequency?: "realtime" | "daily" | "weekly";
  onboarding_status?: boolean;
}

// Merged user profile (better-auth session + backend profile)
export interface UserProfile extends Omit<BackendUserProfile, "id" | "created_at" | "updated_at"> {
  // From better-auth session
  id: string; // This is the better-auth user id
  name: string;
  email: string;
  image?: string | null;
  emailVerified: boolean;
  createdAt: Date;
  updatedAt: Date;

  // From backend API response
  location?: string | null; // UI helper often combines city/country
}
