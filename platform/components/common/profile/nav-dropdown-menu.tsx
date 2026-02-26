"use client";

import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { useAuth } from "@/hooks/use-auth";
import { ChevronDownIcon, LogOutIcon, User, Bell, CircleHelp, ChevronRight, LayoutDashboard } from "lucide-react";
import { usePathname, useRouter } from "next/navigation";
import { Skeleton } from "@/components/ui/skeleton";
import truncateString from "@/utils/truncate-string";
import posthog from "posthog-js";
import { useState } from "react";
import NotificationsDialog from "@/components/sections/notifications/notifications-dialog";
import LogoutConfirmDialog from "./logout-confirm-dialog";
import { cn } from "@/lib/utils";


export default function ProfileDropdownMenu() {
  const { user, logout, isLoading } = useAuth();
  const router = useRouter();
  const pathname = usePathname();

  const [showNotifications, setShowNotifications] = useState(false);
  const [showLogoutConfirm, setShowLogoutConfirm] = useState(false);
  const [isDropdownOpen, setIsDropdownOpen] = useState(false);

  const isDashboard = pathname.includes("/dashboard");

  const handleLogout = () => {
    // Track logout event before resetting PostHog
    posthog.capture("user_logout");
    posthog.reset();

    logout();
    router.push("/");
  };

  if (isLoading) return (
    <>
      <div className="flex items-center gap-4">
        <div className="w-[42px] h-[42px] rounded-full bg-slate-200 animate-pulse" />
        <div className="flex flex-col gap-2">
          <div className="w-36 h-4 rounded-sm bg-slate-200 animate-pulse" />
          <div className="w-44 h-3 rounded-sm bg-slate-200 animate-pulse" />
        </div>
      </div>
    </>
  );

  return (
    <>
      <DropdownMenu open={isDropdownOpen} onOpenChange={setIsDropdownOpen}>
        <DropdownMenuTrigger className="flex items-center gap-3 cursor-pointer focus:outline-none" onClick={() => setIsDropdownOpen((prev) => !prev)}>
          <Avatar className="w-[36px] h-[36px] rounded-full select-none">
            <AvatarImage src={user?.image || undefined} alt={user?.name || ""} />
            <AvatarFallback className="rounded-lg">
              {user?.name?.split(" ")[0]?.charAt(0) || ""}
            </AvatarFallback>
          </Avatar>
          <div className="flex flex-col text-left select-none">
            <span className="font-medium text-sm">{user?.name || ""}</span>
            <span className="text-xs text-muted-foreground truncate">
              {truncateString(user?.email || "", 20)}
            </span>
          </div>
          <ChevronDownIcon className={cn("w-4 h-4 text-muted-foreground", isDropdownOpen && "rotate-180")} />
        </DropdownMenuTrigger>
        <DropdownMenuContent className="w-64" align="end">

          {!isDashboard ? (
            <DropdownMenuItem
              className="cursor-pointer gap-3 py-3 focus:bg-slate-50"
              onSelect={(e) => { e.preventDefault(); router.push("/dashboard"); }}
            >
              <LayoutDashboard className="w-4 h-4 text-muted-foreground" />
              <span className="text-sm">Dashboard</span>
            </DropdownMenuItem>
          ) : null}

          <DropdownMenuItem
            className="cursor-pointer gap-3 py-3 focus:bg-slate-50"
            onSelect={(e) => { e.preventDefault(); setShowNotifications(true); }}
          >
            <Bell className="w-4 h-4 text-muted-foreground" />
            <span className="text-sm">Notifications Preferences</span>
          </DropdownMenuItem>

          {/* <DropdownMenuItem
            className="cursor-pointer gap-3 py-3 focus:bg-slate-50"
            onSelect={() => router.push('/account')}
          >
            <User className="w-4 h-4 text-muted-foreground" />
            <span className="text-sm w-full">Account</span>
            <ChevronRight className="w-3 h-3 text-slate-400" />
          </DropdownMenuItem> */}

          <DropdownMenuSeparator className="bg-slate-100" />

          <DropdownMenuItem
            onSelect={(e) => { e.preventDefault(); setShowLogoutConfirm(true); }}
            variant="destructive"
            className="cursor-pointer gap-3 py-3 focus:bg-destructive/10"
          >
            <LogOutIcon className="w-4 h-4" />
            <span className="text-sm">Logout</span>
          </DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>

      <NotificationsDialog open={showNotifications} onOpenChange={setShowNotifications} />
      <LogoutConfirmDialog open={showLogoutConfirm} onOpenChange={setShowLogoutConfirm} onConfirm={handleLogout} />
    </>
  );
}
