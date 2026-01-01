import { QueryClient } from "@tanstack/react-query";

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 1,
      // Prevent duplicate requests when query key changes rapidly
      // This helps avoid cancelled requests when navigating between tabs
      structuralSharing: true,
      // Keep previous data while fetching new data (prevents flicker)
      placeholderData: (previousData: unknown) => previousData as unknown,
      // Default cache times - can be overridden per query
      staleTime: 5 * 60 * 1000, // 5 minutes default (data considered fresh for 5 min)
      gcTime: 10 * 60 * 1000, // 10 minutes default (data kept in cache for 10 min after unused)
    },
  },
});
