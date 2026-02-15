import { ApiResponse } from "@/types/api";
import { buildApiResponse } from "@/utils/build-api-response";
import { BackendApiEndpoint } from "@/data/backend-api-endpoints";
import { callBackendApi } from "@/utils/backend-api";
import { BackendUserProfile } from "@/types/users";

export class UsersService {
  /**
   * Get complete user profile from backend for the authenticated user.
   * No user_id parameter needed - backend uses authenticated user from token.
   */
  async getUserProfile(): Promise<ApiResponse<BackendUserProfile>> {
    try {
      const response = await callBackendApi({
        method: "GET",
        endpoint: BackendApiEndpoint.USERS_PROFILE,
      });

      if (!response.success) {
        return buildApiResponse({
          success: false,
          error: response.error || "Failed to get user profile",
        });
      }

      return buildApiResponse({
        success: true,
        data: response.data as BackendUserProfile,
        message: "User profile retrieved successfully",
      });
    } catch (error) {
      return buildApiResponse({
        success: false,
        error:
          error instanceof Error
            ? error.message
            : "Network error. Please try again.",
      });
    }
  }

  /**
   * Update user profile for the authenticated user.
   * No user_id parameter needed - backend uses authenticated user from token.
   */
  async updateUserProfile(
    data: Partial<BackendUserProfile>,
  ): Promise<ApiResponse<BackendUserProfile>> {
    try {
      const response = await callBackendApi({
        method: "PUT",
        endpoint: BackendApiEndpoint.USERS_PROFILE,
        data,
      });

      if (!response.success) {
        return buildApiResponse({
          success: false,
          error: response.error || "Failed to update user profile",
        });
      }

      return buildApiResponse({
        success: true,
        data: response.data as BackendUserProfile,
        message: "User profile updated successfully",
      });
    } catch (error) {
      console.error("Users service error:", error);
      return buildApiResponse({
        success: false,
        error:
          error instanceof Error
            ? error.message
            : "Network error. Please try again.",
      });
    }
  }

  /**
   * Update user's current location.
   * Backend limits this to once per day.
   */
  async updateCurrentLocation(data: {
    city: string;
    country: string;
    latitude?: string;
    longitude?: string;
  }): Promise<ApiResponse> {
    try {
      const response = await callBackendApi({
        method: "POST",
        endpoint: BackendApiEndpoint.USERS_CURRENT_LOCATION,
        data,
      });

      if (!response.success) {
        return buildApiResponse({
          success: false,
          error: response.error || "Failed to update location",
        });
      }

      return buildApiResponse({
        success: true,
        message: "Location updated successfully",
      });
    } catch (error) {
      console.error("Users service location update error:", error);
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
