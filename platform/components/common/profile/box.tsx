import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { CheckCircleIcon, XCircleIcon } from "lucide-react";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { cn } from "@/lib/utils";


interface ProfileBoxProps {
    image: string;
    name: string;
    email: string;
    emailVerified: boolean;
    className?: string;
}


export default function ProfileBox({ image, name, email, emailVerified, className }: ProfileBoxProps) {
    const avatarFallback = name
        .split(" ")
        .filter(Boolean)
        .slice(0, 2)
        .map(word => word[0])
        .join("")
        .toUpperCase(); // get first 2 letters of name and make them uppercase

    return (
        <>
            <div className={cn("flex items-center gap-2 border-2 border-black rounded-lg p-2", className)}>
                <Avatar className="h-8 w-8 rounded-lg select-none">
                    <AvatarImage src={image} alt={name} />
                    <AvatarFallback className="rounded-lg">{avatarFallback}</AvatarFallback>
                </Avatar>
                <div className="grid flex-1 text-left text-sm leading-tight">
                    <span className="truncate font-medium">{name}</span>
                    <span className="truncate text-xs">{email}</span>
                </div>
                <Tooltip>
                    <TooltipTrigger asChild>
                        <div className="cursor-help select-none">
                            {emailVerified ? (
                                <CheckCircleIcon className="w-4 h-4 text-green-500" />
                            ) : (
                                <XCircleIcon className="w-4 h-4 text-red-500" />
                            )}
                        </div>
                    </TooltipTrigger>
                    <TooltipContent>
                        {emailVerified ? "Your email is verified with the SSO provider" : "Your email is not verified with the SSO provider"}
                    </TooltipContent>
                </Tooltip>
            </div>
        </>
    )
}


