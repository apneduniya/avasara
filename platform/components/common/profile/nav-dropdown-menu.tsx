"use client";

import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator, DropdownMenuTrigger } from "@/components/ui/dropdown-menu";
import { useAuth } from "@/hooks/use-auth";
import { ChevronDownIcon, LogOutIcon, UserIcon } from "lucide-react";
import { useRouter } from "next/navigation";
import { Skeleton } from "@/components/ui/skeleton";
import truncateString from "@/utils/truncate-string";


export default function ProfileDropdownMenu() {
    const { user, logout, isLoading } = useAuth();
    const router = useRouter();

    const handleLogout = () => {
        logout();
        router.push("/");
    }

    if (isLoading) return <Skeleton className="w-38 h-8 rounded-lg" />;

    return (
        <>
            <DropdownMenu>
                <DropdownMenuTrigger className="flex items-center gap-4 cursor-pointer">
                    <Avatar className="w-[42px] h-[42px] rounded-full select-none">
                        <AvatarImage src={user?.image || ""} alt={user?.name || ""} />
                        <AvatarFallback className="rounded-lg">{user?.name?.split(" ")[0]?.charAt(0) || ""}</AvatarFallback>
                    </Avatar>
                    <div className="flex flex-col text-left">
                        <span className="font-medium text-white">{user?.name || ""}</span>
                        <span className="text-sm text-white truncate">{truncateString(user?.email || "", 20)}</span>
                    </div>
                <ChevronDownIcon fill="white" className="w-7 h-7" />
                </DropdownMenuTrigger>
                <DropdownMenuContent>
                    <DropdownMenuItem className="cursor-pointer">
                        <UserIcon className="w-4 h-4" />
                        Account
                    </DropdownMenuItem>
                    <DropdownMenuSeparator />
                    <DropdownMenuItem onClick={handleLogout} variant="destructive" className="cursor-pointer">
                        <LogOutIcon className="w-4 h-4" />
                        Logout
                    </DropdownMenuItem>
                </DropdownMenuContent>
            </DropdownMenu>
        </>
    )
}


