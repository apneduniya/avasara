"use client";

import { useQuery } from "@tanstack/react-query";
import { OpportunitiesService } from "@/services/opportunities";
import type { OpportunitiesForYouParams } from "@/types/opportunities";

// Query keys for consistent caching
export const opportunitiesKeys = {
  all: ["opportunities"] as const,
  forYou: (userId: string, params: OpportunitiesForYouParams) =>
    [...opportunitiesKeys.all, "forYou", userId, params] as const,
};

const opportunitiesService = new OpportunitiesService();

/**
 * Hook for fetching personalized opportunities for a user
 * @param userId - The user ID to fetch opportunities for
 * @param params - Parameters for fetching opportunities
 * @returns object containing opportunities data, loading states, and helper methods
 */
export function useOpportunitiesForYou(
  userId: string,
  params: OpportunitiesForYouParams = {},
) {
  const {
    data: opportunitiesData,
    isLoading,
    error,
    refetch,
  } = useQuery({
    queryKey: opportunitiesKeys.forYou(userId, params),
    queryFn: async () => {
      if (!userId) throw new Error("User ID is required");
      const response = await opportunitiesService.forYou(params);
      if (!response.success) throw new Error(response.error);
      return response.data;
    },
    enabled: !!userId,
    staleTime: 60_000, // 1 minute (was 5 minutes) - for stale data. When the data is not used for 1 minute, it will be considered stale and a new request will be made.
    gcTime: 5 * 60_000, // 5 minutes - for garbage collection. When the data is not used for 5 minutes, it will be removed from the cache.
    refetchOnWindowFocus: false,
    refetchOnMount: false, // Don't refetch aggressively
    retry: 2,
  });

  return {
    opportunities: opportunitiesData?.data || [],
    pagination: opportunitiesData
      ? {
          totalPages: opportunitiesData.total_pages,
          totalCount: opportunitiesData.total_count,
          pageSize: opportunitiesData.page_size,
          currentPage: params.page || 1,
        }
      : null,
    isLoading,
    error,
    refetch,
    isEmpty: !opportunitiesData || opportunitiesData.data.length === 0,
    hasNextPage: opportunitiesData
      ? opportunitiesData.total_pages
        ? (params.page || 1) < opportunitiesData.total_pages
        : false
      : false,
  };
}
