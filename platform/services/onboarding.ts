import { ApiResponse } from "@/types/api";
import { createApiResponse } from "@/utils/create-api-response";
import { IOnboardingSchema } from "@/schema/onboarding";


export class OnboardingService {
    async submitOnboarding(data: IOnboardingSchema): Promise<ApiResponse> {
        try {
            // const response = await fetch("/api/onboarding", {
            //     method: "POST",
            //     headers: {
            //         "Content-Type": "application/json",
            //     },
            //     body: JSON.stringify(data),
            // });

            // const result: ApiResponse = await response.json();

            // if (!response.ok) {
            //     return createApiResponse({ success: false, error: result.error || "Failed to submit onboarding" });
            // }

            console.log("data", data);

            return createApiResponse({ success: true, message: "Onboarding completed successfully" });
        } catch (error) {
            console.error("Onboarding submission error:", error);
            return createApiResponse({ 
                success: false, 
                error: "Network error. Please try again." 
            });
        }
    }
}
