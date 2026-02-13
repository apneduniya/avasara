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
  bookmarked: (params: OpportunitiesParams) =>
    [...opportunitiesKeys.all, "bookmarked", params] as const,
  search: (params: OpportunitiesParams) =>
    [...opportunitiesKeys.all, "search", params] as const,
};

const opportunitiesService = new OpportunitiesService();

/**
 * Hook for searching opportunities with advanced filters
 * @param params - Parameters for searching opportunities
 * @param enabled - Whether the query should be enabled (default: true)
 * @returns object containing opportunities data, loading states, and helper methods
 */
export function useSearchOpportunities(
  params: OpportunitiesParams = {},
  enabled: boolean = true,
) {
  const {
    data: opportunitiesData,
    isLoading,
    error,
    refetch,
    isFetching,
  } = useQuery({
    queryKey: opportunitiesKeys.search(params),
    queryFn: async ({ signal }) => {
      const response = await opportunitiesService.search(params, signal);
      if (!response.success) throw new Error(response.error);
      return response.data;
    },
    enabled,
    staleTime: 2 * 60_000, // 2 minutes
    gcTime: 10 * 60_000, // 10 minutes
    refetchOnWindowFocus: false,
    retry: 1,
    placeholderData: (previousData) => previousData,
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
    isFetching,
    isRecomputing: false,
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
    isRecomputing: false,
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
 * Hook that tries to fetch personalized opportunities, and falls back to all opportunities
 * if personalized results are empty (e.g., while ranking is in progress).
 * It will periodically retry fetching personalized results in the background.
 */
export function useSmartOpportunities(
  userId: string,
  params: OpportunitiesForYouParams = {},
  enabled: boolean = true
) {

  // 1. Fetch personalized opportunities
  const forYou = useQuery({
    queryKey: opportunitiesKeys.forYou(userId, params),
    queryFn: async ({ signal }) => {
      if (!userId) throw new Error("User ID is required");
      const response = await opportunitiesService.forYou(params, signal);
      if (!response.success) throw new Error(response.error);
      return response.data;
    },
    enabled: enabled && !!userId,
    staleTime: 5 * 60_000,
    gcTime: 15 * 60_000,
    refetchOnWindowFocus: false,
    refetchOnMount: false,
    // If empty result, refetch every 20 seconds to check if rankings are ready
    // Max 3 refetch attempts to avoid infinite polling
    refetchInterval: (query) => {
      const data = query.state.data as any;
      if (data && data.total_count === 0 && query.state.dataUpdateCount <= 2) {
        return 20_000;
      }
      return false;
    },
  });

  const isForYouEmpty = forYou.data && forYou.data.total_count === 0;

  // 2. Fetch all opportunities as fallback
  const allOppParams: OpportunitiesParams = {
    page: params.page,
    type: params.type,
    size: params.size,
  };

  const allOpportunities = useQuery({
    queryKey: opportunitiesKeys.allOpportunities(allOppParams),
    queryFn: async ({ signal }) => {
      const response = await opportunitiesService.getAll(allOppParams, signal);
      if (!response.success) throw new Error(response.error);
      return response.data;
    },
    // Only enable if for-you is empty
    enabled: enabled && !!isForYouEmpty,
    staleTime: 10 * 60_000,
  });

  // Determine which data to show
  // If for-you is empty and we have fallback data, show it
  // But once for-you gets data, React Query will update 'forYou.data' and 'isForYouEmpty' will become false
  const showFallback = isForYouEmpty && allOpportunities.data && allOpportunities.data.total_count > 0;
  const data = showFallback ? allOpportunities.data : forYou.data;

  const isLoading = forYou.isLoading || (isForYouEmpty && allOpportunities.isLoading);
  const error = forYou.error || (isForYouEmpty ? allOpportunities.error : null);

  return {
    opportunities: data?.data || [],
    pagination: data
      ? {
        totalPages: data.total_pages,
        totalCount: data.total_count,
        pageSize: data.page_size,
        currentPage: params.page || 1,
      }
      : null,
    isLoading,
    isRecomputing: isForYouEmpty,
    error,
    refetch: forYou.refetch,
    isEmpty: !data || data.data.length === 0,
    hasNextPage: data
      ? data.total_pages
        ? (params.page || 1) < data.total_pages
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
    isRecomputing: false,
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
 * Hook for fetching opportunities bookmarked by the user
 * @param params - Parameters for fetching opportunities
 * @param enabled - Whether the query should be enabled (default: true)
 * @returns object containing opportunities data, loading states, and helper methods
 */
export function useBookmarkedOpportunities(
  params: OpportunitiesParams = {},
  enabled: boolean = true,
) {
  const {
    data: opportunitiesData,
    isLoading,
    error,
    refetch,
  } = useQuery({
    queryKey: opportunitiesKeys.bookmarked(params),
    queryFn: async ({ signal }) => {
      const response = await opportunitiesService.getBookmarked(params, signal);
      if (!response.success) throw new Error(response.error);
      return response.data;
    },
    enabled,
    staleTime: 5 * 60_000,
    gcTime: 15 * 60_000,
    refetchOnWindowFocus: false,
    refetchOnMount: true,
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
    isRecomputing: false,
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
