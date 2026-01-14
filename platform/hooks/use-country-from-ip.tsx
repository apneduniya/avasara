"use client";

import { useState, useEffect } from "react";

const COUNTRY_CACHE_KEY = "detected_country";
const CACHE_DURATION = 24 * 60 * 60 * 1000; // 24 hours

interface CachedCountry {
  country: string;
  timestamp: number;
}

/**
 * Hook to detect user's country from IP address.
 * Uses Vercel geolocation API and caches the result.
 */
export function useCountryFromIP(options: { enabled?: boolean } = {}) {
  const { enabled = true } = options;
  const [country, setCountry] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(enabled);

  useEffect(() => {
    if (!enabled) {
      setIsLoading(false);
      return;
    }

    // Check cache first
    const cached = getCachedCountry();
    if (cached) {
      setCountry(cached);
      setIsLoading(false);
      return;
    }

    // Fetch from API
    const fetchCountry = async () => {
      try {
        const response = await fetch("/api/get-location");
        const data = await response.json();
        
        if (data.success && data.country) {
          setCountry(data.country);
          cacheCountry(data.country);
        }
      } catch (error) {
        // Silently fail - country detection is optional
        console.debug("Failed to detect country from IP:", error);
      } finally {
        setIsLoading(false);
      }
    };

    fetchCountry();
  }, [enabled]);

  return { country, isLoading };
}

function getCachedCountry(): string | null {
  if (typeof window === "undefined") return null;
  
  try {
    const cached = localStorage.getItem(COUNTRY_CACHE_KEY);
    if (!cached) return null;
    
    const { country, timestamp }: CachedCountry = JSON.parse(cached);
    const now = Date.now();
    
    // Check if cache is still valid
    if (now - timestamp < CACHE_DURATION) {
      return country;
    }
    
    // Cache expired, remove it
    localStorage.removeItem(COUNTRY_CACHE_KEY);
    return null;
  } catch {
    return null;
  }
}

function cacheCountry(country: string) {
  if (typeof window === "undefined") return;
  
  try {
    const cached: CachedCountry = {
      country,
      timestamp: Date.now(),
    };
    localStorage.setItem(COUNTRY_CACHE_KEY, JSON.stringify(cached));
  } catch {
    // Silently fail if localStorage is not available
  }
}

