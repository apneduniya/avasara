"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { NotificationsService } from "@/services/notifications";
import { IUpdateNotificationPreferencesRequest } from "@/types/notifications";
import { useAuth, authKeys } from "./use-auth";

const notificationsService = new NotificationsService();

export const notificationsKeys = {
  all: ["notifications"] as const,
  preferences: () => [...notificationsKeys.all, "preferences"] as const,
  channelsStatus: () => [...notificationsKeys.all, "channels-status"] as const,
};

export function useNotificationPreferences() {
  const queryClient = useQueryClient();
  const { userId } = useAuth();

  const {
    data: preferences,
    isLoading: isPreferencesLoading,
    error: preferencesError,
    refetch: refetchPreferences,
  } = useQuery({
    queryKey: notificationsKeys.preferences(),
    queryFn: async () => {
      const response = await notificationsService.getPreferences();
      if (!response.success) throw new Error(response.error);
      return response.data;
    },
    staleTime: 5 * 60_000,
  });

  const {
    data: channelsStatus,
    isLoading: isStatusLoading,
    error: statusError,
    refetch: refetchStatus,
  } = useQuery({
    queryKey: notificationsKeys.channelsStatus(),
    queryFn: async () => {
      const response = await notificationsService.getChannelsStatus();
      if (!response.success) throw new Error(response.error);
      return response.data;
    },
    staleTime: 30_000,
  });

  const updateMutation = useMutation({
    mutationFn: (data: IUpdateNotificationPreferencesRequest) =>
      notificationsService.updatePreferences(data),
    onSuccess: (response) => {
      if (response.success) {
        queryClient.setQueryData(notificationsKeys.preferences(), response.data);
        queryClient.invalidateQueries({ queryKey: notificationsKeys.channelsStatus() });
        
        // Also invalidate the user profile cache so alerts update immediately
        if (userId) {
          queryClient.invalidateQueries({ queryKey: authKeys.profile(userId) });
        }
      }
    },
  });

  const connectPokeMutation = useMutation({
    mutationFn: (apiKey: string) => notificationsService.connectPoke(apiKey),
    onSuccess: (response) => {
      if (response.success) {
        queryClient.invalidateQueries({ queryKey: notificationsKeys.preferences() });
        queryClient.invalidateQueries({ queryKey: notificationsKeys.channelsStatus() });
        if (userId) {
          queryClient.invalidateQueries({ queryKey: authKeys.profile(userId) });
        }
      }
    },
  });

  const disconnectPokeMutation = useMutation({
    mutationFn: () => notificationsService.disconnectPoke(),
    onSuccess: (response) => {
      if (response.success) {
        queryClient.invalidateQueries({ queryKey: notificationsKeys.preferences() });
        queryClient.invalidateQueries({ queryKey: notificationsKeys.channelsStatus() });
        if (userId) {
          queryClient.invalidateQueries({ queryKey: authKeys.profile(userId) });
        }
      }
    },
  });

  const getTelegramBotLink = async () => {
    const response = await notificationsService.getTelegramBotLink();
    if (!response.success) throw new Error(response.error);
    return response.data;
  };

  return {
    preferences,
    channelsStatus,
    isLoading: isPreferencesLoading || isStatusLoading,
    error: preferencesError || statusError,
    updatePreferences: updateMutation.mutateAsync,
    isUpdating: updateMutation.isPending,
    connectPoke: connectPokeMutation.mutateAsync,
    disconnectPoke: disconnectPokeMutation.mutateAsync,
    isPokeConnecting: connectPokeMutation.isPending,
    isPokeDisconnecting: disconnectPokeMutation.isPending,
    getTelegramBotLink,
    refetch: refetchPreferences,
    refetchStatus,
  };
}
