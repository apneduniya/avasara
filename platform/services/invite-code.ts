import { ApiResponse } from "@/types/api";
import { buildApiResponse } from "@/utils/build-api-response";
import { BackendApiEndpoint } from "@/data/backend-api-endpoints";
import { callBackendApi } from "@/utils/backend-api";


interface ValidateInviteCodeResponse {
    valid: boolean;
    inviter_user_id?: string;
    error?: string;
    redeemed?: boolean;
}

export class InviteCodeService {
    /**
     * Validate an invite code without redeeming it.
     * 
     * Use this when user first visits with an invite code to check if it's valid.
     * This does NOT increment the usage count.
     * 
     * @param code - The invite code to validate
     * @param email - Optional email if the code is email-restricted
     * @returns API response with validation result and inviter_user_id if valid
     */
    async validateInviteCode(code: string, email?: string): Promise<ApiResponse<ValidateInviteCodeResponse>> {
        try {
            const response = await callBackendApi<ValidateInviteCodeResponse>({
                method: "POST",
                endpoint: BackendApiEndpoint.INVITE_CODES_VALIDATE,
                data: {
                    code,
                    email,
                },
            });

            if (!response.success) {
                return buildApiResponse({
                    success: false,
                    error: response.error || "Failed to validate invite code",
                });
            }

            return buildApiResponse({
                success: true,
                data: response.data,
            });
        } catch (error: unknown) {
            console.error("Invite code validation error:", error);
            
            // Handle different error scenarios
            if (error && typeof error === 'object' && 'data' in error) {
                const errorData = error as { data?: { error?: string } };
                if (errorData.data?.error) {
                    return buildApiResponse({
                        success: false,
                        error: errorData.data.error,
                        data: { valid: false, error: errorData.data.error },
                    });
                }
            }
            
            return buildApiResponse({
                success: false,
                error: error instanceof Error ? error.message : "Network error. Please try again.",
                data: { valid: false },
            });
        }
    }

    /**
     * Redeem an invite code (increment usage count).
     * 
     * Call this when the user actually completes registration/onboarding.
     * This will validate the code and then increment its usage count.
     * 
     * @param code - The invite code to redeem
     * @param email - Optional email if the code is email-restricted
     * @returns API response with redemption result and inviter_user_id if successful
     */
    async redeemInviteCode(code: string, email?: string): Promise<ApiResponse<ValidateInviteCodeResponse>> {
        try {
            const response = await callBackendApi<ValidateInviteCodeResponse>({
                method: "POST",
                endpoint: BackendApiEndpoint.INVITE_CODES_REDEEM,
                data: {
                    code,
                    email,
                },
            });

            if (!response.success) {
                return buildApiResponse({
                    success: false,
                    error: response.error || "Failed to redeem invite code",
                });
            }

            return buildApiResponse({
                success: true,
                data: response.data,
            });
        } catch (error: unknown) {
            console.error("Invite code redemption error:", error);
            
            // Handle different error scenarios
            if (error && typeof error === 'object' && 'data' in error) {
                const errorData = error as { data?: { error?: string } };
                if (errorData.data?.error) {
                    return buildApiResponse({
                        success: false,
                        error: errorData.data.error,
                        data: { valid: false, redeemed: false, error: errorData.data.error },
                    });
                }
            }
            
            return buildApiResponse({
                success: false,
                error: error instanceof Error ? error.message : "Network error. Please try again.",
                data: { valid: false, redeemed: false },
            });
        }
    }
}
