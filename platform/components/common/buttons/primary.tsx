import { cn } from "@/lib/utils";


export default function PrimaryButton({ className = "", children, type = "button" }: { className?: string, children: React.ReactNode, type?: "button" | "submit" | "reset" }) {
    return (
        <button className={cn("bg-blue-primary text-white px-7 py-4 rounded-2xl border-2 border-black select-none cursor-pointer", className)} type={type}>
            {children}
        </button>
    );
}


