"use client";

import { useQuery } from "@tanstack/react-query";
import { StatsService } from "@/services/stats";
import type { PublicOpportunitiesStats } from "@/types/stats";

// Query keys for consistent caching
export const opportunityStatsKeys = {
  all: ["opportunity-stats"] as const,
  byCurrency: (currency: string) =>
    [...opportunityStatsKeys.all, currency.toLowerCase()] as const,
};

const statsService = new StatsService();

/**
 * Hook for fetching public opportunity stats (total value + count).
 *
 * By default it requests stats in USD; you can pass a different currency code
 * (e.g. "inr", "eur", "sol") which will be validated by the backend.
 */
export function useOpportunityStats(currency: string = "usd", options: { enabled?: boolean } = {}) {
  const { enabled = true } = options;
  const { data, isLoading, error, refetch } = useQuery({
    queryKey: opportunityStatsKeys.byCurrency(currency),
    queryFn: async () => {
      const response = await statsService.getPublicOpportunitiesStats(currency);
      if (!response.success || !response.data) {
        throw new Error(response.error || "Failed to fetch opportunity stats");
      }
      return response.data as PublicOpportunitiesStats;
    },
    staleTime: 4 * 60 * 60 * 1000, // 4 hours (increased from 2 hours to match backend cache)
    retry: 1,
    enabled,
  });

  return {
    stats: data ?? null,
    isLoading,
    error,
    refetch,
    hasData: !!data,
    totalValueSymbol: data?.total_opportunity_value.symbol ?? "",
    totalValueAmount: data?.total_opportunity_value.amount ?? 0,
    opportunityListed: data?.opportunity_listed ?? 0,
  };
}
