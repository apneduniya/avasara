"use client";

import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator, DropdownMenuTrigger } from "@/components/ui/dropdown-menu";
import { useAuth } from "@/hooks/use-auth";
import { ChevronDownIcon, LogOutIcon, UserIcon } from "lucide-react";
import { useRouter } from "next/navigation";
import { Skeleton } from "@/components/ui/skeleton";


export default function ProfileNavDropdownMenu() {
    const { user, logout, isLoading } = useAuth();
    const router = useRouter();

    console.log(user?.image);

    const handleLogout = () => {
        logout();
        router.push("/");
    }

    if (isLoading) return <Skeleton className="w-38 h-8 rounded-lg" />;

    return (
        <>
            <DropdownMenu>
                <DropdownMenuTrigger className="flex items-center gap-2 cursor-pointer hover:bg-gray-100/50 rounded-lg p-2">
                    <Avatar className="w-8 h-8 rounded-lg">
                        <AvatarImage src={user?.image || ""} alt={user?.name || ""} />
                        <AvatarFallback className="rounded-lg">{user?.name?.split(" ")[0]?.charAt(0) || ""}</AvatarFallback>
                    </Avatar>
                    <span className="truncate text-sm font-medium">{user?.name || ""}</span>
                    <ChevronDownIcon className="w-4 h-4" />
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


