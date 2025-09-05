"use client"

import { cn } from "@/lib/utils";
import { ArrowRightIcon } from "lucide-react";


export default function PillBanner(
    {
        title,
        onClick = () => { },
        className = "",
    }: {
        title: string,
        onClick?: () => void,
        className?: string,
    }
) {
    return (
        <>
            <button className={cn("bg-white rounded-full px-4 py-1 cursor-pointer border border-gray-200 flex items-center gap-3 hover:bg-gray-100 transition-colors select-none", className)} onClick={onClick}>
                <p className="md:text-sm text-xs text-gray-500">{title}</p>
                <ArrowRightIcon className="w-3 h-3 md:w-4 md:h-4 text-gray-500 -rotate-45" />
            </button>
        </>
    );
}


