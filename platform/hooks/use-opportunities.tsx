'use client';

import { useQuery } from "@tanstack/react-query";
import { OpportunitiesService } from "@/services/opportunities";
import type { IOpportunitiesPaginationParams } from "@/types/opportunities";


// Query keys for consistent caching
export const opportunitiesKeys = {
    all: ['opportunities'] as const,
    forYou: (userId: string, paginationParams: IOpportunitiesPaginationParams) => 
        [...opportunitiesKeys.all, 'forYou', userId, paginationParams] as const,
};

const opportunitiesService = new OpportunitiesService();


/**
 * Hook for fetching personalized opportunities for a user
 * @param userId - The user ID to fetch opportunities for
 * @param paginationParams - Pagination parameters
 * @returns object containing opportunities data, loading states, and helper methods
 */
export function useOpportunitiesForYou(userId: string, paginationParams: IOpportunitiesPaginationParams = {}) {
    const {
        data: opportunitiesData,
        isLoading,
        error,
        refetch,
    } = useQuery({
        queryKey: opportunitiesKeys.forYou(userId, paginationParams),
        queryFn: async () => {
            if (!userId) throw new Error('User ID is required');
            const response = await opportunitiesService.forYou(paginationParams);
            if (!response.success) throw new Error(response.error);
            return response.data;
        },
        enabled: !!userId,
        staleTime: 5 * 60 * 1000, // 5 minutes
        retry: 2,
    });

    return {
        opportunities: opportunitiesData?.data || [],
        pagination: opportunitiesData ? {
            totalPages: opportunitiesData.total_pages,
            totalCount: opportunitiesData.total_count,
            pageSize: opportunitiesData.page_size,
            currentPage: paginationParams.page || 1,
        } : null,
        isLoading,
        error,
        refetch,
        isEmpty: !opportunitiesData || opportunitiesData.data.length === 0,
        hasNextPage: opportunitiesData ? 
            (opportunitiesData.total_pages ? (paginationParams.page || 1) < opportunitiesData.total_pages : false) : 
            false,
    };
}
