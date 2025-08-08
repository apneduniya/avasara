import { cn } from "@/lib/utils";


export default function PrimaryButton({ className = "", children }: { className?: string, children: React.ReactNode }) {
    return (
        <button className={cn("bg-[var(--blue-primary)] text-white px-7 py-4 rounded-2xl border-2 border-black select-none cursor-pointer", className)}>
            {children}
        </button>
    );
}


