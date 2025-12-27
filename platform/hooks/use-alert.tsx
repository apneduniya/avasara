"use client";

import { useAuth } from "./use-auth";
import { ALERT_CONFIGS } from "@/data/alerts";
import { AlertConfig } from "@/types/alerts";

/**
 * Hook to get the current alert that should be displayed
 * 
 * Returns the highest priority alert that matches the user's current state.
 * Only one alert is shown at a time (PM trick: never show more than one).
 * 
 * @returns The alert config to display, or null if no alerts should be shown
 */
export function useAlert(): AlertConfig | null {
  const { user } = useAuth();

  // Get all alerts that should be shown based on user state
  const activeAlerts = ALERT_CONFIGS.filter((config) =>
    config.condition(user),
  );

  // If no alerts match, return null
  if (activeAlerts.length === 0) {
    return null;
  }

  // Sort by priority descending and return the highest priority alert
  // PM trick: never show more than one alert at a time
  const sortedAlerts = activeAlerts.sort((a, b) => b.priority - a.priority);
  return sortedAlerts[0];
}

