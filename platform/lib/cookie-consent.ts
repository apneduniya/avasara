/**
 * Cookie Consent Utilities
 * Handles storage and retrieval of cookie consent preferences
 */

export interface CookieConsent {
  essential: boolean; // Always true, cannot be disabled
  analytics: boolean; // User's choice for analytics cookies
  timestamp: number; // When consent was given
  version: string; // Policy version for future updates
}

const CONSENT_STORAGE_KEY = "avasara_cookie_consent";
const CONSENT_VERSION = "1.0.0"; // Update this when privacy policy changes significantly

/**
 * Get stored cookie consent from localStorage
 */
export function getStoredConsent(): CookieConsent | null {
  if (typeof window === "undefined") return null;

  try {
    const stored = localStorage.getItem(CONSENT_STORAGE_KEY);
    if (!stored) return null;

    const consent: CookieConsent = JSON.parse(stored);

    // Validate consent structure
    if (
      typeof consent.essential === "boolean" &&
      typeof consent.analytics === "boolean" &&
      typeof consent.timestamp === "number" &&
      typeof consent.version === "string"
    ) {
      // Check if consent version matches (re-request if policy updated)
      if (consent.version !== CONSENT_VERSION) {
        return null;
      }
      return consent;
    }
  } catch (error) {
    console.error("Error reading cookie consent:", error);
  }

  return null;
}

/**
 * Store cookie consent to localStorage
 */
export function storeConsent(consent: Omit<CookieConsent, "timestamp" | "version">): void {
  if (typeof window === "undefined") return;

  try {
    const fullConsent: CookieConsent = {
      ...consent,
      essential: true, // Always true
      timestamp: Date.now(),
      version: CONSENT_VERSION,
    };

    localStorage.setItem(CONSENT_STORAGE_KEY, JSON.stringify(fullConsent));
  } catch (error) {
    console.error("Error storing cookie consent:", error);
  }
}

/**
 * Check if user has given consent for analytics
 */
export function hasAnalyticsConsent(): boolean {
  // Bypassing for now as requested to directly track users
  return true;
}

/**
 * Check if user has given any consent
 */
export function hasConsent(): boolean {
  // Bypassing for now as requested
  return true;
}

/**
 * Clear stored consent (for testing or user request)
 */
export function clearConsent(): void {
  if (typeof window === "undefined") return;
  localStorage.removeItem(CONSENT_STORAGE_KEY);
}

