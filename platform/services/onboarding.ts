import { ApiResponse } from "@/types/api";
import { buildApiResponse } from "@/utils/build-api-response";
import { BackendApiEndpoint } from "@/data/backend-api-endpoints";
import { callBackendApi } from "@/utils/backend-api";
import { KeySkill } from "@/types/default";

interface IBackendOnboardingData {
  user_id?: string;
  full_name: string;
  email: string;
  professional_status:
  | "student"
  | "employed"
  | "freelancer"
  | "intern"
  | "indie hacker"
  | "other"; // Backend expects these exact values
  key_skills: KeySkill[];
  delivery_channel: {
    preferred_channel?: "telegram" | "whatsapp" | "poke" | null;
    is_telegram?: boolean;
    telegram_username?: string | null;
    is_whatsapp?: boolean;
    whatsapp_phone_number?: string | null;
    whatsapp_verified?: boolean;
    is_poke?: boolean;
    poke_key_hint?: string | null;
    is_email?: boolean;
    has_delivery_channel_connected_before?: boolean;
  };
  invited_by_user_id?: string;
  city?: string;
  country?: string;
  latitude?: string;
  longitude?: string;
}

export class OnboardingService {
  async submitOnboarding(data: IBackendOnboardingData): Promise<ApiResponse> {
    try {
      const response = await callBackendApi({
        method: "POST",
        endpoint: BackendApiEndpoint.USERS_ONBOARDING,
        data,
      });

      if (!response.success) {
        return buildApiResponse({
          success: false,
          error: response.error || "Failed to submit onboarding",
        });
      }

      return buildApiResponse({
        success: true,
        message: "Onboarding completed successfully",
      });
    } catch (error) {
      console.error("Onboarding service error:", error);
      return buildApiResponse({
        success: false,
        error:
          error instanceof Error
            ? error.message
            : "Network error. Please try again.",
      });
    }
  }
}
