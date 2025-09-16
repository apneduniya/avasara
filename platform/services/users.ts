import { ApiResponse } from "@/types/api";
import { buildApiResponse } from "@/utils/build-api-response";
import { BackendApiEndpoint } from "@/data/backend-api-endpoints";
import { callBackendApi } from "@/utils/backend-api";
import { BackendUserProfile } from "@/types/users";

export class UsersService {
    /**
     * Get complete user profile from backend
     */
    async getUserProfile(userId: string): Promise<ApiResponse<BackendUserProfile>> {
        try {
            const response = await callBackendApi({ 
                method: "GET", 
                endpoint: BackendApiEndpoint.USERS_PROFILE,
                params: {
                    user_id: userId
                }
            });

            if (!response.success) {
                return buildApiResponse({ success: false, error: response.error || "Failed to get user profile" });
            }

            return buildApiResponse({ 
                success: true, 
                data: response.data as BackendUserProfile,
                message: "User profile retrieved successfully" 
            });

        } catch (error) {
            console.error("Users service error:", error);
            return buildApiResponse({ 
                success: false, 
                error: error instanceof Error ? error.message : "Network error. Please try again." 
            });
        }
    }

    /**
     * Update user profile
     */
    async updateUserProfile(userId: string, data: Partial<BackendUserProfile>): Promise<ApiResponse<BackendUserProfile>> {
        try {
            const response = await callBackendApi({ 
                method: "PUT", 
                endpoint: BackendApiEndpoint.USERS_PROFILE,
                params: {
                    user_id: userId
                },
                data
            });

            if (!response.success) {
                return buildApiResponse({ success: false, error: response.error || "Failed to update user profile" });
            }

            return buildApiResponse({ 
                success: true, 
                data: response.data as BackendUserProfile,
                message: "User profile updated successfully" 
            });

        } catch (error) {
            console.error("Users service error:", error);
            return buildApiResponse({ 
                success: false, 
                error: error instanceof Error ? error.message : "Network error. Please try again." 
            });
        }
    }
}