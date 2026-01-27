"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { useCookieConsentContext } from "@/providers/cookie-consent-provider";
import CookieSettingsDialog from "./cookie-settings-dialog";
import Link from "next/link";
import { XIcon } from "lucide-react";

export default function CookieConsent() {
  const { hasConsent, acceptAll, rejectAll } = useCookieConsentContext();
  const [showSettings, setShowSettings] = useState(false);
  const [isVisible, setIsVisible] = useState(false);

  // Don't show if consent already given or if dismissed
  if (hasConsent || !isVisible) {
    return null;
  }

  return (
    <>
      <div
        className="fixed bottom-4 left-4 right-4 sm:left-auto sm:right-4 z-50 w-auto sm:w-full max-w-md mx-auto sm:mx-0 bg-white border border-gray-200 rounded-lg shadow-lg p-4 sm:p-5 animate-in slide-in-from-bottom-5 fade-in-0 duration-300"
        role="dialog"
        aria-labelledby="cookie-consent-title"
        aria-describedby="cookie-consent-description"
      >
        <button
          onClick={() => setIsVisible(false)}
          className="absolute top-3 right-3 text-gray-400 hover:text-gray-600 transition-colors"
          aria-label="Close cookie consent"
        >
          <XIcon className="h-4 w-4" />
        </button>

        <div className="pr-6">
          <h3
            id="cookie-consent-title"
            className="text-sm font-semibold text-gray-900 mb-2"
          >
            We use cookies
          </h3>
          <p
            id="cookie-consent-description"
            className="text-sm text-gray-600 mb-4"
          >
            We use cookies and analytics to improve your experience.{" "}
            <Link
              href="/privacy-policy"
              className="text-blue-600 hover:underline underline-offset-2"
            >
              Learn more
            </Link>
          </p>
        </div>

        <div className="flex flex-col gap-2">
          <div className="flex gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={rejectAll}
              className="flex-1"
            >
              Reject
            </Button>
            <Button
              variant="default"
              size="sm"
              onClick={acceptAll}
              className="flex-1"
            >
              Accept
            </Button>
          </div>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => setShowSettings(true)}
            className="w-full text-xs"
          >
            Customize preferences
          </Button>
        </div>
      </div>
      <CookieSettingsDialog
        open={showSettings}
        onOpenChange={setShowSettings}
      />
    </>
  );
}

