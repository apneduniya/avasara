import { cn } from "@/lib/utils";
import { MouseEventHandler } from "react";


interface ShadowBoxProps {
    children: React.ReactNode;
    onClick?: () => MouseEventHandler<HTMLDivElement>;
    className?: string;
    childrenClassName?: string;
    variant?: "bottom-right" | "bottom-left" | "top-right" | "top-left" | "bottom";
}

export default function ShadowBox({ children, onClick, className, childrenClassName, variant = "bottom-right" }: ShadowBoxProps) {
    return (
        <>
            <div className={cn("relative w-full min-h-12 min-w-72 md:min-w-96", className)} onClick={onClick}>
                <div className={cn("flex items-center gap-4 py-5 px-6 border-2 border-black rounded-xl bg-white w-full relative z-0", childrenClassName)}>
                    {children}
                </div>

                {/* Back */}
                <div
                    className={cn(
                        "w-full h-full absolute bg-black rounded-xl -z-10",
                        variant === "bottom-right" && "top-1 left-1",
                        variant === "bottom-left" && "bottom-1 right-1",
                        variant === "top-right" && "bottom-1 left-1",
                        variant === "top-left" && "top-1 left-1",
                        variant === "bottom" && "top-1"
                    )}
                ></div>
            </div>
        </>
    )
}


