import { ApiResponse } from "@/types/api";
import { buildApiResponse } from "@/utils/build-api-response";
import platformLogoData from "@/data/platform-logo.json";
import { callBackendApi } from "@/utils/backend-api";
import { BackendApiEndpoint } from "@/data/backend-api-endpoints";
import { IOpportunity, OpportunitiesForYouParams } from "@/types/opportunities";
import { PageResponse } from "@/types/common";


export type MockOpportunity = {
    id: number;
    platform: keyof typeof platformLogoData;
    title: string;
    description: string;
    created_at: Date;
};

export class OpportunitiesService {
    async getRealtimeOpportunities(): Promise<ApiResponse<MockOpportunity[]>> {
        const mockData: MockOpportunity[] = [
            {
                id: 1,
                platform: "x",
                title: "Design a New Swarm Agent for Eremos (On-Chain Behavior Detection)",
                description: "Your task is to propose a new Eremos agent. This is't just about code (yet) - it's about conceptual thinking.",
                created_at: new Date(),
            },
            {
                id: 2,
                platform: "x",
                title: "Design a New Swarm Agent for Eremos (On-Chain Behavior Detection)",
                description: "Your task is to propose a new Eremos agent. This is't just about code (yet) - it's about conceptual thinking.",
                created_at: new Date(),
            },
            {
                id: 3,
                platform: "x",
                title: "Design a New Swarm Agent for Eremos (On-Chain Behavior Detection)",
                description: "Your task is to propose a new Eremos agent. This is't just about code (yet) - it's about conceptual thinking.",
                created_at: new Date(),
            },
            {
                id: 4,
                platform: "x",
                title: "Design a New Swarm Agent for Eremos (On-Chain Behavior Detection)",
                description: "Your task is to propose a new Eremos agent. This is't just about code (yet) - it's about conceptual thinking.",
                created_at: new Date(),
            },
            {
                id: 5,
                platform: "x",
                title: "Design a New Swarm Agent for Eremos (On-Chain Behavior Detection)",
                description: "Your task is to propose a new Eremos agent. This is't just about code (yet) - it's about conceptual thinking.",
                created_at: new Date(),
            },
        ];

        return buildApiResponse({ success: true, data: mockData });
    }

    async forYou(params: OpportunitiesForYouParams): Promise<ApiResponse<PageResponse<IOpportunity>>> {
        try {
            const response: ApiResponse<PageResponse<IOpportunity>> = await callBackendApi({
                endpoint: BackendApiEndpoint.OPPORTUNITIES_FOR_YOU,
                method: "GET",
                params: {
                    page: params.page?.toString() || "1",
                    size: params.size?.toString() || "25",
                    sort: params.sort?.toString() || "created_at",
                    direction: params.direction || "DESC",
                    // Optional deadline filter: "day" | "week" | "month" | "year"
                    ...(params.deadline ? { deadline: params.deadline } : {}),
                    // Optional type filter: "bounties" | "projects" | "grants" | "events"
                    ...(params.type ? { type: params.type } : {})
                }
            });

            if (!response.success) {
                return buildApiResponse({ success: false, error: response.error || "Failed to get opportunities for you" });
            }

            const opportunitiesData = response.data;
            if (!opportunitiesData) {
                return buildApiResponse({ success: false, error: "Invalid data format received from backend" });
            }

            // Map over the actual opportunities array and add platform logos
            const opportunitiesWithLogos = opportunitiesData.data.map((opportunity) => ({
                ...opportunity,
                platform_logo: platformLogoData[opportunity.platform_name as keyof typeof platformLogoData]
            }));

            // Return the complete paginated response with updated opportunities
            const paginatedResponse: PageResponse<IOpportunity> = {
                data: opportunitiesWithLogos,
                total_pages: opportunitiesData.total_pages,
                total_count: opportunitiesData.total_count,
                page_size: opportunitiesData.page_size
            };

            return buildApiResponse({ success: true, data: paginatedResponse });
        } catch (error) {
            return buildApiResponse({ success: false, error: error instanceof Error ? error.message : "Network error. Please try again.", message: "Failed to get opportunities for you" });
        }
    }
}
