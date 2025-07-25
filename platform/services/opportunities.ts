import { ApiResponse } from "@/types/api";
import { createApiResponse } from "@/utils/create-api-response";


export type MockOpportunity = {
    id: number;
    platform: string;
    title: string;
    description: string;
    created_at: Date;
};

export class OpportunitiesService {
    async getRealtimeOpportunities(): Promise<ApiResponse<MockOpportunity[]>> {
        const mockData: MockOpportunity[] = [
            {
                id: 1,
                platform: "X",
                title: "Design a New Swarm Agent for Eremos (On-Chain Behavior Detection)",
                description: "Your task is to propose a new Eremos agent. This is't just about code (yet) - it's about conceptual thinking.",
                created_at: new Date(),
            },
            {
                id: 2,
                platform: "X",
                title: "Design a New Swarm Agent for Eremos (On-Chain Behavior Detection)",
                description: "Your task is to propose a new Eremos agent. This is't just about code (yet) - it's about conceptual thinking.",
                created_at: new Date(),
            },
            {
                id: 3,
                platform: "X",
                title: "Design a New Swarm Agent for Eremos (On-Chain Behavior Detection)",
                description: "Your task is to propose a new Eremos agent. This is't just about code (yet) - it's about conceptual thinking.",
                created_at: new Date(),
            },
            {
                id: 4,
                platform: "X",
                title: "Design a New Swarm Agent for Eremos (On-Chain Behavior Detection)",
                description: "Your task is to propose a new Eremos agent. This is't just about code (yet) - it's about conceptual thinking.",
                created_at: new Date(),
            },
            {
                id: 5,
                platform: "X",
                title: "Design a New Swarm Agent for Eremos (On-Chain Behavior Detection)",
                description: "Your task is to propose a new Eremos agent. This is't just about code (yet) - it's about conceptual thinking.",
                created_at: new Date(),
            },
        ];

        return createApiResponse({ success: true, data: mockData });
    }
}
