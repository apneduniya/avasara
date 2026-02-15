"use client";

import { useEffect } from "react";
import { useAuth } from "./use-auth";
import { UsersService } from "@/services/users";

const usersService = new UsersService();

const LAST_LOCATION_SYNC_TIMESTAMP_KEY = "last_location_sync_timestamp";

/**
 * Hook to automatically sync user's current location with the backend.
 * Runs once on mount if the user is authenticated.
 * Once per day 
 */
export function useLocationSync() {
  const { isAuthenticated, isOnboardingCompleted, user } = useAuth();

  useEffect(() => {
    const syncLocation = async () => {
      if (!user) return;

      // 1. Check if we've already synced in the last 24 hours locally
      const lastSync = localStorage.getItem(LAST_LOCATION_SYNC_TIMESTAMP_KEY);
      const now = Date.now();

      if (lastSync) {
        const lastSyncTime = parseInt(lastSync, 10);
        const twentyFourHours = 24 * 60 * 60 * 1000; // 24 hours in milliseconds
        if (now - lastSyncTime < twentyFourHours) {
          return; // Skip sync, already done recently
        }
      }

      try {
        // 2. Get location from Vercel edge (via our API route)
        const response = await fetch("/api/get-location");
        const data = await response.json();

        if (data.success && data.city && data.country) {
          // 3. Send to backend
          const syncResponse = await usersService.updateCurrentLocation({
            city: data.city,
            country: data.country,
            latitude: data.latitude,
            longitude: data.longitude,
          });

          if (syncResponse.success) {
            // 4. Update local sync timestamp
            localStorage.setItem(LAST_LOCATION_SYNC_TIMESTAMP_KEY, now.toString());
          }
        }
      } catch (error) {
        // Silently fail - location sync is a background enhancement
        console.error("Failed to sync location:", error);
      }
    };

    if (isAuthenticated && isOnboardingCompleted) {
      syncLocation();
    }
  }, [isAuthenticated, isOnboardingCompleted, user]);
}
