"use client";

import { useState, useEffect } from "react";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { useCookieConsentContext } from "@/providers/cookie-consent-provider";
import Link from "next/link";

export default function CookieSettingsDialog({
  open,
  onOpenChange,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}) {
  const { consent, savePreferences } = useCookieConsentContext();
  const [analyticsEnabled, setAnalyticsEnabled] = useState(
    consent?.analytics ?? false
  );

  // Update local state when consent changes
  useEffect(() => {
    setAnalyticsEnabled(consent?.analytics ?? false);
  }, [consent]);

  const handleSave = () => {
    savePreferences(analyticsEnabled);
    onOpenChange(false);
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[500px]">
        <DialogHeader>
          <DialogTitle>Cookie Preferences</DialogTitle>
          <DialogDescription>
            Manage your cookie preferences. You can enable or disable different
            types of cookies below.{" "}
            <Link
              href="/privacy-policy"
              className="text-blue-600 hover:underline underline-offset-2"
            >
              Learn more in our Privacy Policy
            </Link>
            .
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4 py-4">
          {/* Essential Cookies */}
          <div className="flex items-start justify-between gap-4 p-4 border rounded-lg bg-gray-50">
            <div className="flex-1">
              <h4 className="font-semibold text-sm mb-1">Essential Cookies</h4>
              <p className="text-sm text-gray-600">
                These cookies are necessary for the website to function and
                cannot be disabled. They include authentication, security, and
                session management cookies.
              </p>
            </div>
            <div className="flex items-center">
              <span className="text-sm font-medium text-gray-700">Always On</span>
            </div>
          </div>

          {/* Analytics Cookies */}
          <div className="flex items-start justify-between gap-4 p-4 border rounded-lg">
            <div className="flex-1">
              <h4 className="font-semibold text-sm mb-1">Analytics Cookies</h4>
              <p className="text-sm text-gray-600 mb-2">
                These cookies help us understand how visitors interact with our
                website by collecting and reporting information anonymously. We
                use Google Analytics, PostHog, and Vercel Analytics.
              </p>
              <div className="text-xs text-gray-500 space-y-1">
                <p>
                  •{" "}
                  <Link
                    href="https://policies.google.com/privacy"
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-blue-600 hover:underline"
                  >
                    Google Analytics Privacy Policy
                  </Link>
                </p>
                <p>
                  •{" "}
                  <Link
                    href="https://posthog.com/privacy"
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-blue-600 hover:underline"
                  >
                    PostHog Privacy Policy
                  </Link>
                </p>
                <p>
                  •{" "}
                  <Link
                    href="https://vercel.com/legal/privacy-policy"
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-blue-600 hover:underline"
                  >
                    Vercel Privacy Policy
                  </Link>
                </p>
              </div>
            </div>
            <div className="flex items-center">
              <label className="relative inline-flex items-center cursor-pointer">
                <input
                  type="checkbox"
                  checked={analyticsEnabled}
                  onChange={(e) => setAnalyticsEnabled(e.target.checked)}
                  className="sr-only peer"
                />
                <div className="w-11 h-6 bg-gray-200 peer-focus:outline-none peer-focus:ring-2 peer-focus:ring-blue-500 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-blue-600"></div>
              </label>
            </div>
          </div>
        </div>

        <DialogFooter className="flex-col sm:flex-row gap-2">
          <Button variant="outline" onClick={() => onOpenChange(false)}>
            Cancel
          </Button>
          <Button onClick={handleSave}>Save Preferences</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

