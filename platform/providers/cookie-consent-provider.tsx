"use client";

import { createContext, useContext, ReactNode } from "react";
import { useCookieConsent } from "@/hooks/use-cookie-consent";

interface CookieConsentContextType {
  consent: ReturnType<typeof useCookieConsent>["consent"];
  isLoading: boolean;
  hasConsent: boolean;
  hasAnalyticsConsent: boolean;
  acceptAll: () => void;
  rejectAll: () => void;
  savePreferences: (analytics: boolean) => void;
  clear: () => void;
}

const CookieConsentContext = createContext<CookieConsentContextType | undefined>(
  undefined
);

export function CookieConsentProvider({ children }: { children: ReactNode }) {
  const cookieConsent = useCookieConsent();

  return (
    <CookieConsentContext.Provider value={cookieConsent}>
      {children}
    </CookieConsentContext.Provider>
  );
}

export function useCookieConsentContext() {
  const context = useContext(CookieConsentContext);
  if (context === undefined) {
    throw new Error(
      "useCookieConsentContext must be used within a CookieConsentProvider"
    );
  }
  return context;
}

