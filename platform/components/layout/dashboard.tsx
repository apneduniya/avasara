"use client";

import Image from "next/image";
import Link from "next/link";
import basicInfo from "@/data/basic.json";
import links from "@/data/links.json";
import ProfileNavDropdownMenu from "@/components/common/profile/nav-dropdown-menu";
import { cn } from "@/lib/utils";
import DashboardSidebar from "@/components/sections/dashboard/sidebar";
import useMediaQuery from "@/hooks/use-media-query";
import styles from "@/styles/navbar.module.css";
import { useState, useEffect } from "react";
import { useAuth } from "@/hooks/use-auth";
import { useRouter } from "next/navigation";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import truncateString from "@/utils/truncate-string";
import { Skeleton } from "@/components/ui/skeleton";
import GlobalAlert from "@/components/common/alerts/global-alert";
import NotificationsDialog from "@/components/sections/notifications/notifications-dialog";
import LogoutConfirmDialog from "@/components/common/profile/logout-confirm-dialog";
import posthog from "posthog-js";


export default function DashboardOutlet({
  children,
  className,
}: {
  children: React.ReactNode;
  className?: string;
}) {
  const { isAuthenticated, isOnboardingCompleted, isLoading, isProfileLoaded } = useAuth();
  const router = useRouter();
  const isTablet = useMediaQuery("(max-width: 1024px)");
  const isMobile = useMediaQuery("(max-width: 768px)");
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
        <nav className="sticky top-0 left-0 right-0 z-50 bg-white w-full px-4 md:px-8 lg:px-16 py-4 flex flex-row items-center justify-between border-b border-slate-200">
          {isSmallLaptop ? <TabletNav /> : <LaptopNav />}
        </nav>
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

function TabletNav() {
  const [isActive, setIsActive] = useState(false);
  const { user, logout, isLoading } = useAuth();
  const router = useRouter();
  const [showNotifications, setShowNotifications] = useState(false);
  const [showLogoutConfirm, setShowLogoutConfirm] = useState(false);

  const handleLogout = () => {
    // Track logout event before resetting PostHog
    posthog.capture("user_logout");
    posthog.reset();

    logout();
    router.push("/");
  };

  const handleClick = () => {
    setIsActive(!isActive);
  };

  const menu = (
    <button onClick={handleClick}>
      <svg
        className={cn(
          styles.mobileHam,
          styles.mobileHam1,
          isActive && styles.mobileHamActive,
        )}
        viewBox="0 0 100 100"
        width="52"
      >
        <path
          className={cn(styles.mobileHamLine, styles.mobileHamTop)}
          d="m 30,33 h 40 c 0,0 9.044436,-0.654587 9.044436,-8.508902 0,-7.854315 -8.024349,-11.958003 -14.89975,-10.85914 -6.875401,1.098863 -13.637059,4.171617 -13.637059,16.368042 v 40"
        />
        <path
          className={cn(styles.mobileHamLine, styles.mobileHamMiddle)}
          d="m 30,47 h 40"
        />
        <path
          className={cn(styles.mobileHamLine, styles.mobileHamBottom)}
          d="m 30,61 h 40 c 12.796276,0 15.357889,-11.717785 15.357889,-26.851538 0,-15.133752 -4.786586,-27.274118 -16.667516,-27.274118 -11.88093,0 -18.499247,6.994427 -18.435284,17.125656 l 0.252538,40"
        />
      </svg>
    </button>
  );

  const userDetails = (
    <>
      <div className="w-full flex items-center gap-4 border-b border-slate-200 p-8 pb-4">
        <Avatar className="w-8 h-8 rounded-full select-none">
          <AvatarImage src={user?.image || undefined} alt={user?.name || ""} />
          <AvatarFallback className="rounded-lg">
            {user?.name?.split(" ")[0]?.charAt(0) || ""}
          </AvatarFallback>
        </Avatar>
        <div className="flex flex-col text-left">
          <span className="text-sm font-medium">{user?.name || ""}</span>
          <span className="text-xs truncate">
            {truncateString(user?.email || "", 20)}
          </span>
        </div>
      </div>
    </>
  );

  const menuItems = (
    <div className="flex flex-col items-start h-dvh w-dvw bg-white fixed top-0 right-0 z-50">
      {userDetails}
      <div className="w-full flex flex-col gap-4 p-8">
        {/* Dashboard Links */}
        {links.dashboardLinks.map((link, index) => (
          <Link key={index} href={link.href} onClick={handleClick}>
            <span className="text-sm hover:text-blue-primary transition-colors text-slate-600 cursor-pointer">
              {link.label}
            </span>
          </Link>
        ))}
        {/* Addtional Dashboard Links for mobile navs */}
        {links.addtionalMobileDashboardLinks.map((link, index) => (
          <Link key={index} href={link.href} onClick={handleClick}>
            <span className="text-sm hover:text-blue-primary transition-colors text-slate-600 cursor-pointer">
              {link.label}
            </span>
          </Link>
        ))}
        {/* Notifications Preferences */}
        <hr />
        <span className="text-sm hover:text-blue-primary transition-colors text-slate-600 cursor-pointer" onClick={(e) => { e.preventDefault(); handleClick(); setShowNotifications(true); }}>
          <span className="text-sm">Notifications Preferences</span>
        </span>
        {/* Logout */}
        <hr />
        {isLoading ? (
          <Skeleton className="w-full h-8 rounded-lg" />
        ) : (
          <span
            className="text-sm transition-colors text-red-600 hover:text-red-700 flex items-center cursor-pointer"
            onClick={(e) => { e.preventDefault(); handleClick(); setShowLogoutConfirm(true); }}
          >
            Logout
          </span>
        )}
      </div>
    </div>
  );

  return (
    <>
      <div className="w-full flex flex-row items-center justify-between">
        <Link href="/dashboard">
          <Image
            src={basicInfo.logo}
            alt={basicInfo.name}
            width={44}
            height={42}
            priority
            loading="eager"
            fetchPriority="high"
          />
        </Link>
        {menu}
        {isActive && menuItems}
      </div>

      <NotificationsDialog open={showNotifications} onOpenChange={setShowNotifications} />
      <LogoutConfirmDialog open={showLogoutConfirm} onOpenChange={setShowLogoutConfirm} onConfirm={handleLogout} />
    </>
  );
}

function LaptopNav() {
  return (
    <>
      <div className="w-full flex flex-row items-center justify-between gap-12 m-auto">
        <Link href="/dashboard">
          <Image
            src={basicInfo.logo}
            alt={basicInfo.name}
            width={64}
            height={62}
            priority
            loading="eager"
            fetchPriority="high"
          />
        </Link>
        <div className="flex flex-row items-center gap-12">
          {links.dashboardLinks.map((link, index) => (
            <Link key={index} href={link.href}>
              <span className="">{link.label}</span>
            </Link>
          ))}
        </div>
        <ProfileNavDropdownMenu />
      </div>
    </>
  );
}
