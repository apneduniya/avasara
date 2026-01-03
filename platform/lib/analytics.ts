/**
 * Google Analytics 4 Event Tracking Utility
 * 
 * Only tracks events if:
 * 1. Analytics consent is granted
 * 2. gtag is available
 * 
 * See docs/GOOGLE_ANALYTICS_EVENTS.md for event definitions
 */

import { hasAnalyticsConsent } from "./cookie-consent";

// gtag type is declared in google-analytics.tsx
// We reference it here without redeclaring

/**
 * Track a GA4 event
 * Only fires if analytics consent is granted
 */
export function trackGA4Event(
  eventName: string,
  parameters?: Record<string, any>
): void {
  // Check if analytics consent is granted
  if (!hasAnalyticsConsent()) {
    return;
  }

  // Check if gtag is available
  if (typeof window === "undefined" || !window.gtag) {
    if (process.env.NODE_ENV === "development") {
      console.debug(`[GA4] Event not tracked (gtag not available): ${eventName}`, parameters);
    }
    return;
  }

  try {
    const eventParams: Record<string, any> = {
      ...parameters,
    };

    // Add page context if available
    if (typeof window !== "undefined") {
      eventParams.page_location = window.location.href;
    }
    if (typeof document !== "undefined") {
      eventParams.page_title = document.title;
    }

    window.gtag("event", eventName, eventParams);
  } catch (error) {
    console.error(`[GA4] Error tracking event ${eventName}:`, error);
  }
}

/**
 * Get traffic source from URL parameters or referrer
 */
export function getTrafficSource(): "organic" | "direct" | "referral" | "social" {
  if (typeof window === "undefined") return "direct";

  const urlParams = new URLSearchParams(window.location.search);
  const utmSource = urlParams.get("utm_source");
  const referrer = document.referrer;

  if (utmSource) {
    if (["google", "bing", "yahoo", "duckduckgo"].includes(utmSource.toLowerCase())) {
      return "organic";
    }
    if (["facebook", "twitter", "x", "linkedin", "instagram"].includes(utmSource.toLowerCase())) {
      return "social";
    }
    return "referral";
  }

  if (referrer) {
    const referrerHost = new URL(referrer).hostname;
    if (["google.com", "bing.com", "yahoo.com", "duckduckgo.com"].some(domain => referrerHost.includes(domain))) {
      return "organic";
    }
    if (["facebook.com", "twitter.com", "x.com", "linkedin.com", "instagram.com"].some(domain => referrerHost.includes(domain))) {
      return "social";
    }
    return "referral";
  }

  return "direct";
}

