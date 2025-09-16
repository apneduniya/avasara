import { cn } from "@/lib/utils";
import DotPulse from "./dot-pulse";
import type { MouseEventHandler, ReactNode } from "react";


interface PrimaryButtonProps {
    className?: string;
    children: ReactNode;
    type?: "button" | "submit" | "reset";
    loading?: boolean;
    disabled?: boolean;
    onClick?: MouseEventHandler<HTMLButtonElement>;
}

export default function PrimaryButton({ 
    className = "",
    children,
    type = "button",
    loading = false,
    disabled = false,
    onClick,
}: PrimaryButtonProps) {
    return (
        <button 
            className={cn(
                "bg-blue-primary text-white px-7 py-4 rounded-2xl border-2 border-black select-none cursor-pointer min-h-[60px]",
                disabled && "opacity-50 cursor-not-allowed",
                loading && "opacity-50 cursor-not-allowed",
                !loading && !disabled && "hover:bg-blue-primary/90",
                className
            )}
            type={type}
            disabled={disabled || loading}
            onClick={onClick}
        >
            {
                loading ? (
                    <DotPulse 
                        color="white" 
                        size="medium"
                    />
                ) : (
                    children
                )
            }
        </button>
    );
}


