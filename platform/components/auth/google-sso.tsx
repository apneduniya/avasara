"use client";

import { useState } from "react";
import { authClient } from "@/lib/auth-client";
import Image from "next/image";
import ShadowBox from "@/components/common/shadow-box";
import { cn } from "@/lib/utils";
import posthog from "posthog-js";

type GoogleSSOProps = {
  className?: string;
  callbackURL?: string;
  label?: string;
};

export default function GoogleSSO({
  className,
  callbackURL = "/dashboard",
  label = "Continue with Google",
}: GoogleSSOProps) {
  const [isLoading, setIsLoading] = useState(false);

  const handleClick = async () => {
    try {
      setIsLoading(true);

      // Track Google SSO click event
      posthog.capture("google_sso_clicked", {
        callbackURL: callbackURL,
      });

      // Better-auth automatically uses redirects on mobile browsers
      // iOS Safari blocks pop-ups, so redirect mode is used automatically
      await authClient.signIn.social({
        provider: "google",
        callbackURL: callbackURL,
      });
    } catch (error) {
      // Surfaceably log; UI is minimal by design
      console.error("Google sign-in failed", error);
      posthog.captureException(error);
      setIsLoading(false);
    }
  };

  return (
    <div aria-busy={isLoading} aria-disabled={isLoading}>
      <ShadowBox
        onClick={isLoading ? undefined : handleClick}
        className={cn(
          "cursor-pointer max-w-96 select-none",
          isLoading ? "opacity-70 pointer-events-none" : "",
          className,
        )}
        childrenClassName="justify-center"
      >
        <Image
          src="/assets/logo/google.webp"
          alt="Google"
          width={24}
          height={24}
          className="w-6 h-6"
        />
        <p>{isLoading ? "Signing in..." : label}</p>
      </ShadowBox>
    </div>
  );
}
