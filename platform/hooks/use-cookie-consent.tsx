"use client";

import { useState, useEffect, useCallback } from "react";
import {
  getStoredConsent,
  storeConsent,
  hasAnalyticsConsent,
  hasConsent,
  clearConsent,
  type CookieConsent,
} from "@/lib/cookie-consent";

export function useCookieConsent() {
  const [consent, setConsent] = useState<CookieConsent | null>({
    essential: true,
    analytics: true,
    timestamp: Date.now(),
    version: "1.0.0",
  });
  const [isLoading, setIsLoading] = useState(false);

  // Load consent on mount (we still want to check if they had a preference, but for now we follow the "directly track" instruction)
  useEffect(() => {
    const stored = getStoredConsent();
    if (stored) {
      setConsent(stored);
    }
    setIsLoading(false);
  }, []);

  // Accept all cookies
  const acceptAll = useCallback(() => {
    const newConsent: Omit<CookieConsent, "timestamp" | "version"> = {
      essential: true,
      analytics: true,
    };
    storeConsent(newConsent);
    setConsent({
      ...newConsent,
      timestamp: Date.now(),
      version: "1.0.0",
    });
  }, []);

  // Reject all non-essential cookies
  const rejectAll = useCallback(() => {
    const newConsent: Omit<CookieConsent, "timestamp" | "version"> = {
      essential: true,
      analytics: false,
    };
    storeConsent(newConsent);
    setConsent({
      ...newConsent,
      timestamp: Date.now(),
      version: "1.0.0",
    });
  }, []);

  // Save custom preferences
  const savePreferences = useCallback((analytics: boolean) => {
    const newConsent: Omit<CookieConsent, "timestamp" | "version"> = {
      essential: true,
      analytics,
    };
    storeConsent(newConsent);
    setConsent({
      ...newConsent,
      timestamp: Date.now(),
      version: "1.0.0",
    });
  }, []);

  // Clear consent (for testing or user request)
  const clear = useCallback(() => {
    clearConsent();
    setConsent(null);
  }, []);

  return {
    consent,
    isLoading,
    // For now, we bypass consent and directly track
    hasConsent: true,
    hasAnalyticsConsent: true,
    acceptAll,
    rejectAll,
    savePreferences,
    clear,
  };
}

