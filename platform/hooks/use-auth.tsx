"use client";

import { useEffect } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { authClient } from "@/lib/auth-client";
import { UsersService } from "@/services/users";
import { UserProfile, BackendUserProfile } from "@/types/users";
import posthog from "posthog-js";

// Query keys for consistent caching
export const authKeys = {
  all: ["auth"] as const,
  session: () => [...authKeys.all, "session"] as const,
  profile: (userId: string) => [...authKeys.all, "profile", userId] as const,
};

const usersService = new UsersService();

/**
 * Unified auth hook that combines better-auth session with backend user profile
 * @returns object containing auth data, profile data, loading states, and helper methods
 */
export function useAuth() {
  const queryClient = useQueryClient();

  // Get session from better-auth
  const {
    data: session,
    isPending: isSessionPending,
    error: sessionError,
  } = authClient.useSession();

  const userId = session?.user?.id;
  const isAuthenticated = !!userId;

  // Get user profile from backend (only if authenticated)
  const {
    data: profileData,
    isLoading: isProfileLoading,
    isFetching: isProfileFetching,
    error: profileError,
    refetch: refetchProfile,
  } = useQuery({
    queryKey: authKeys.profile(userId!),
    queryFn: async () => {
      if (!userId) throw new Error("User not authenticated");
      const response = await usersService.getUserProfile();
      // If backend doesn't have a profile yet (404 or similar), return null instead of throwing
      return response.success ? response.data : null;
    },
    enabled: !!userId,
    staleTime: 10 * 60 * 1000, // 10 minutes (increased from 5 minutes)
    retry: (failureCount, error) => {
      // Retry on 404 (profile might not be created yet) or network errors
      // This handles race conditions where profile is being created
      if (failureCount < 3) {
        return true;
      }
      return false;
    },
    retryDelay: (attemptIndex) => Math.min(1000 * 2 ** attemptIndex, 5000), // Exponential backoff: 1s, 2s, 4s
  });

  // Merge session data with profile data
  const user: UserProfile | null = userId
    ? {
        // Always include session fields so UI can show basic identity even without backend profile
        id: session!.user!.id,
        name: session!.user!.name,
        email: session!.user!.email,
        image: session!.user!.image,
        emailVerified: session!.user!.emailVerified,
        createdAt: session!.user!.createdAt,
        updatedAt: session!.user!.updatedAt,
        // If profile exists, merge it; else provide sensible defaults
        user_id: profileData?.user_id ?? userId,
        full_name: profileData?.full_name ?? (session!.user!.name || ""),
        city: profileData?.city ?? undefined,
        country: profileData?.country ?? undefined,
        professional_status: profileData?.professional_status ?? "other",
        years_of_experience: profileData?.years_of_experience ?? undefined,
        key_skills: profileData?.key_skills ?? [],
        language: profileData?.language ?? undefined,
        linkedin_url: profileData?.linkedin_url ?? "",
        twitter_url: profileData?.twitter_url ?? "",
        portfolio_link: profileData?.portfolio_link ?? "",
        additional_information: profileData?.additional_information ?? null,
        opportunity_delivery_channel:
          profileData?.opportunity_delivery_channel ?? {
            is_telegram: false,
            is_whatsapp: false,
            whatsapp_verified: false,
            is_email: true,
          },
        preferred_currency: profileData?.preferred_currency ?? "USD",
        status: profileData?.status ?? "active",
        onboarding_status: profileData?.onboarding_status ?? false,
        onboarding_completed: profileData?.onboarding_completed ?? false,
        technical_skills: profileData?.technical_skills ?? [],
        notifications_paused: profileData?.notifications_paused ?? false,
        notification_frequency: profileData?.notification_frequency ?? "realtime",
      }
    : null;

  // Update profile mutation
  const updateProfileMutation = useMutation({
    mutationFn: async (data: Partial<BackendUserProfile>) => {
      if (!userId) throw new Error("User not authenticated");
      const response = await usersService.updateUserProfile(data);
      if (!response.success) throw new Error(response.error);
      return response.data;
    },
    onSuccess: (updatedProfile) => {
      // Update the profile cache
      queryClient.setQueryData(authKeys.profile(userId!), updatedProfile);
    },
  });

  // Identify user in PostHog when authenticated and profile is loaded
  useEffect(() => {
    if (isAuthenticated && userId && user) {
      posthog.identify(userId, {
        email: user.email,
        name: user.name,
        full_name: user.full_name,
        professional_status: user.professional_status,
        skills: user.key_skills,
        city: user.city,
        country: user.country,
        onboarding_completed: user.onboarding_status,
        years_of_experience: user.years_of_experience,
      });
    }
  }, [isAuthenticated, userId, user]);

  return {
    // Authentication state
    isAuthenticated,
    userId,
    session,

    // User data (merged session + profile)
    user,

    // Loading states
    isLoading: isSessionPending || isProfileLoading,
    isSessionLoading: isSessionPending,
    isProfileLoading,
    isProfileFetching,
    isProfileLoaded: !isProfileLoading && !isProfileFetching && (
      profileData !== null && profileData !== undefined || // Has data
      (profileData === null && profileError !== undefined) // No data but query completed with error
    ),

    // Error states
    error: sessionError || profileError,
    sessionError,
    profileError,

    // Profile data
    profile: profileData,

    // Helper methods
    isEmailVerified: user?.emailVerified || false,
    isOnboardingCompleted: user?.onboarding_status || false,
    getUserName: () => user?.name || "",
    getUserEmail: () => user?.email || "",
    getUserImage: () => user?.image || "",

    // Actions
    updateProfile: updateProfileMutation.mutate,
    updateProfileAsync: updateProfileMutation.mutateAsync,
    isUpdatingProfile: updateProfileMutation.isPending,
    refetchProfile,

    // Logout
    logout: () => authClient.signOut(),
  };
}
