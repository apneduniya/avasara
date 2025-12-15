export type PublicOpportunitiesStats = {
    total_opportunity_value: {
        symbol: string;
        amount: number; // integer from backend
    };
    opportunity_listed: number;
};

