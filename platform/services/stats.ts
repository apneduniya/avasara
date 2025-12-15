import { ApiResponse } from "@/types/api";
import { buildApiResponse } from "@/utils/build-api-response";
import { BackendApiEndpoint } from "@/data/backend-api-endpoints";
import { callBackendApi } from "@/utils/backend-api";
import type { PublicOpportunitiesStats } from "@/types/stats";


export class StatsService {
    /**
     * Get public opportunities stats from backend.
     *
     * This hits `/stats/public/opportunities?currency=xxx` on the backend and returns:
     * {
     *   total_opportunity_value: { symbol: string; amount: number },
     *   opportunity_listed: number
     * }
     */
    async getPublicOpportunitiesStats(currency: string = "usd"): Promise<ApiResponse<PublicOpportunitiesStats>> {
        try {
            const response = await callBackendApi<PublicOpportunitiesStats>({
                method: "GET",
                endpoint: BackendApiEndpoint.STATS_PUBLIC_OPPORTUNITIES,
                params: {
                    currency,
                },
            });

            if (!response.success || !response.data) {
                return buildApiResponse({
                    success: false,
                    error: response.error || "Failed to fetch opportunities stats",
                });
            }

            return buildApiResponse({
                success: true,
                data: response.data,
                message: "Opportunities stats fetched successfully",
            });
        } catch (error) {
            return buildApiResponse({
                success: false,
                error: error instanceof Error ? error.message : "Network error. Please try again.",
                message: "Failed to fetch opportunities stats",
            });
        }
    }
}

