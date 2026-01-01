"use client";

import { useQuery } from "@tanstack/react-query";
import { OpportunitiesService } from "@/services/opportunities";
import type { OpportunitiesForYouParams, OpportunitiesParams } from "@/types/opportunities";

// Query keys for consistent caching
export const opportunitiesKeys = {
  all: ["opportunities"] as const,
  forYou: (userId: string, params: OpportunitiesForYouParams) =>
    [...opportunitiesKeys.all, "forYou", userId, params] as const,
  allOpportunities: (params: OpportunitiesParams) =>
    [...opportunitiesKeys.all, "all", params] as const,
};

const opportunitiesService = new OpportunitiesService();

/**
 * Hook for fetching personalized opportunities for a user
 * @param userId - The user ID to fetch opportunities for
 * @param params - Parameters for fetching opportunities
 * @param enabled - Whether the query should be enabled (default: true if userId exists)
 * @returns object containing opportunities data, loading states, and helper methods
 */
export function useOpportunitiesForYou(
  userId: string,
  params: OpportunitiesForYouParams = {},
  enabled: boolean = true,
) {
  const {
    data: opportunitiesData,
    isLoading,
    error,
    refetch,
  } = useQuery({
    queryKey: opportunitiesKeys.forYou(userId, params),
    queryFn: async ({ signal }) => {
      if (!userId) throw new Error("User ID is required");
      const response = await opportunitiesService.forYou(params, signal);
      if (!response.success) throw new Error(response.error);
      return response.data;
    },
    enabled: enabled && !!userId,
    staleTime: 10 * 60_000, // 10 minutes - data considered fresh for 10 minutes (increased from 1 minute)
    gcTime: 30 * 60_000, // 30 minutes - data kept in cache for 30 minutes after unused (increased from 5 minutes)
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

/**
 * Hook for fetching non-personalized opportunities (all opportunities with optional filters)
 * @param params - Parameters for fetching opportunities
 * @param enabled - Whether the query should be enabled (default: true)
 * @returns object containing opportunities data, loading states, and helper methods
 */
export function useOpportunities(
  params: OpportunitiesParams = {},
  enabled: boolean = true,
) {
  const {
    data: opportunitiesData,
    isLoading,
    error,
    refetch,
  } = useQuery({
    queryKey: opportunitiesKeys.allOpportunities(params),
    queryFn: async ({ signal }) => {
      const response = await opportunitiesService.getAll(params, signal);
      if (!response.success) throw new Error(response.error);
      return response.data;
    },
    enabled,
    staleTime: 10 * 60_000, // 10 minutes (increased from 1 minute)
    gcTime: 30 * 60_000, // 30 minutes (increased from 5 minutes)
    refetchOnWindowFocus: false,
    refetchOnMount: false,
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
