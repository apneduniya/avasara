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
  const [consent, setConsent] = useState<CookieConsent | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  // Load consent on mount
  useEffect(() => {
    const stored = getStoredConsent();
    setConsent(stored);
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
    hasConsent: consent !== null,
    hasAnalyticsConsent: consent?.analytics === true,
    acceptAll,
    rejectAll,
    savePreferences,
    clear,
  };
}

