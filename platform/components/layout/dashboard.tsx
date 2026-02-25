"use client";

import DashboardSidebar from "@/components/sections/dashboard/sidebar";
import useMediaQuery from "@/hooks/use-media-query";
import { useEffect } from "react";
import { useAuth } from "@/hooks/use-auth";
import { useRouter } from "next/navigation";
import GlobalAlert from "@/components/common/alerts/global-alert";
import DashboardNav from "@/components/layout/dashboard-nav";
import { cn } from "@/lib/utils";


export default function DashboardOutlet({
  children,
  className,
}: {
  children: React.ReactNode;
  className?: string;
}) {
  const { isAuthenticated, isOnboardingCompleted, isLoading, isProfileLoaded } = useAuth();
  const router = useRouter();
  const isSmallLaptop = useMediaQuery("(max-width: 1280px)");

  // Only redirect if profile has been loaded and we're certain onboarding is not completed
  // This prevents race conditions where profile is still loading after onboarding completion
  useEffect(() => {
    if (isLoading || !isProfileLoaded) return;

    // Only redirect if we're sure onboarding is not completed
    if (isAuthenticated && !isOnboardingCompleted) {
      router.replace("/onboarding");
    }
  }, [isAuthenticated, isOnboardingCompleted, isLoading, isProfileLoaded, router]);

  return (
    <>
      <div className="min-h-dvh w-full flex flex-col">
        <DashboardNav bottomBorder />
        <GlobalAlert />
        <main
          className={cn(
            "flex-1 overflow-y-auto flex flex-row justify-end px-4 md:px-8 lg:px-16",
            className,
          )}
        >
          {children}
          {!isSmallLaptop && <DashboardSidebar />}
        </main>
      </div>
    </>
  );
}
