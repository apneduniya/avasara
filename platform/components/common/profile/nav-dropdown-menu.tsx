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
import { ChevronDownIcon, LogOutIcon, UserIcon } from "lucide-react";
import { useRouter } from "next/navigation";
import { Skeleton } from "@/components/ui/skeleton";
import truncateString from "@/utils/truncate-string";
import posthog from "posthog-js";

export default function ProfileDropdownMenu() {
  const { user, logout, isLoading } = useAuth();
  const router = useRouter();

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
        <Skeleton className="w-[42px] h-[42px] rounded-full" />
        <div className="flex flex-col gap-2">
          <Skeleton className="w-36 h-4 rounded-sm" />
          <Skeleton className="w-44 h-3 rounded-sm" />
        </div>
      </div>
    </>
  );

  return (
    <>
      <DropdownMenu>
        <DropdownMenuTrigger className="flex items-center gap-4 cursor-pointer">
          <Avatar className="w-[42px] h-[42px] rounded-full select-none">
            <AvatarImage src={user?.image || undefined} alt={user?.name || ""} />
            <AvatarFallback className="rounded-lg">
              {user?.name?.split(" ")[0]?.charAt(0) || ""}
            </AvatarFallback>
          </Avatar>
          <div className="flex flex-col text-left">
            <span className="font-medium">{user?.name || ""}</span>
            <span className="text-sm truncate">
              {truncateString(user?.email || "", 20)}
            </span>
          </div>
          <ChevronDownIcon className="w-7 h-7" />
        </DropdownMenuTrigger>
        <DropdownMenuContent className="w-44">
          <DropdownMenuItem
            onClick={handleLogout}
            variant="destructive"
            className="cursor-pointer"
          >
            <LogOutIcon className="w-4 h-4" />
            Logout
          </DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>
    </>
  );
}
