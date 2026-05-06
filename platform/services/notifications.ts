import { ApiResponse } from "@/types/api";
import { buildApiResponse } from "@/utils/build-api-response";
import { callBackendApi } from "@/utils/backend-api";
import { BackendApiEndpoint } from "@/data/backend-api-endpoints";
import { INotificationPreferences, IUpdateNotificationPreferencesRequest, IDeliveryChannelStatus, IPokeConnectionResponse } from "@/types/notifications";

export class NotificationsService {
  async getPreferences(): Promise<ApiResponse<INotificationPreferences>> {
    try {
      const response = await callBackendApi<INotificationPreferences>({
        endpoint: BackendApiEndpoint.NOTIFICATIONS_PREFERENCES,
        method: "GET",
      });

      if (!response.success) {
        return buildApiResponse({
          success: false,
          error: response.error || "Failed to get notification preferences",
        });
      }

      return buildApiResponse({
        success: true,
        data: response.data,
      });
    } catch (error) {
      return buildApiResponse({
        success: false,
        error: error instanceof Error ? error.message : "Failed to get notification preferences",
      });
    }
  }

  async updatePreferences(
    data: IUpdateNotificationPreferencesRequest
  ): Promise<ApiResponse<INotificationPreferences>> {
    try {
      const response = await callBackendApi<INotificationPreferences>({
        endpoint: BackendApiEndpoint.NOTIFICATIONS_PREFERENCES,
        method: "PUT",
        data,
      });

      if (!response.success) {
        return buildApiResponse({
          success: false,
          error: response.error || "Failed to update notification preferences",
        });
      }

      return buildApiResponse({
        success: true,
        data: response.data,
      });
    } catch (error) {
      return buildApiResponse({
        success: false,
        error: error instanceof Error ? error.message : "Failed to update notification preferences",
      });
    }
  }

  async getChannelsStatus(): Promise<ApiResponse<IDeliveryChannelStatus>> {
    try {
      const response = await callBackendApi<IDeliveryChannelStatus>({
        endpoint: BackendApiEndpoint.NOTIFICATIONS_CHANNELS_STATUS,
        method: "GET",
      });

      if (!response.success) {
        return buildApiResponse({
          success: false,
          error: response.error || "Failed to get channel statuses",
        });
      }

      return buildApiResponse({
        success: true,
        data: response.data,
      });
    } catch (error) {
      return buildApiResponse({
        success: false,
        error: error instanceof Error ? error.message : "Failed to get channel statuses",
      });
    }
  }

  async getTelegramBotLink(): Promise<ApiResponse<string>> {
    try {
      const response = await callBackendApi<string>({
        endpoint: BackendApiEndpoint.NOTIFICATIONS_TELEGRAM_BOT_LINK,
        method: "GET",
      });

      if (!response.success) {
        return buildApiResponse({
          success: false,
          error: response.error || "Failed to get Telegram bot link",
        });
      }

      return buildApiResponse({
        success: true,
        data: response.data,
      });
    } catch (error) {
      return buildApiResponse({
        success: false,
        error: error instanceof Error ? error.message : "Failed to get Telegram bot link",
      });
    }
  }

  async connectPoke(apiKey: string): Promise<ApiResponse<IPokeConnectionResponse>> {
    try {
      const response = await callBackendApi<IPokeConnectionResponse>({
        endpoint: BackendApiEndpoint.NOTIFICATIONS_POKE_CONNECT,
        method: "POST",
        data: { api_key: apiKey },
      });

      if (!response.success) {
        return buildApiResponse({
          success: false,
          error: response.error || "Failed to connect Poke",
        });
      }

      return buildApiResponse({
        success: true,
        data: response.data,
      });
    } catch (error) {
      return buildApiResponse({
        success: false,
        error: error instanceof Error ? error.message : "Failed to connect Poke",
      });
    }
  }

  async disconnectPoke(): Promise<ApiResponse<IPokeConnectionResponse>> {
    try {
      const response = await callBackendApi<IPokeConnectionResponse>({
        endpoint: BackendApiEndpoint.NOTIFICATIONS_POKE_DISCONNECT,
        method: "DELETE",
      });

      if (!response.success) {
        return buildApiResponse({
          success: false,
          error: response.error || "Failed to disconnect Poke",
        });
      }

      return buildApiResponse({
        success: true,
        data: response.data,
      });
    } catch (error) {
      return buildApiResponse({
        success: false,
        error: error instanceof Error ? error.message : "Failed to disconnect Poke",
      });
    }
  }
}
