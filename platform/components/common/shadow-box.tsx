import { cn } from "@/lib/utils";


interface ShadowBoxProps {
    children: React.ReactNode;
    onClick: () => void;
    className?: string;
    childrenClassName?: string;
}

export default function ShadowBox({ children, onClick, className, childrenClassName }: ShadowBoxProps) {
    return (
        <>
            <div className={cn("relative w-full min-h-12 min-w-72 md:min-w-96", className)} onClick={onClick}>
                <div className={cn("flex items-center gap-4 py-5 px-6 border-2 border-black rounded-xl bg-white w-full relative z-0", childrenClassName)}>
                    {children}
                </div>

                {/* Back */}
                <div className="w-full h-full absolute top-1 left-1 bg-black rounded-xl -z-10"></div>
            </div>
        </>
    )
}


