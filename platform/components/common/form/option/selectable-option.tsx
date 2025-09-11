import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";


interface SelectableOptionProps {
    children: React.ReactNode;
    selected: boolean;
    onSelect: () => void;
    className?: string;
    disabled?: boolean;
    recommended?: boolean;
    variant?: "primary" | "light";
}


export default function SelectableOption({ selected, onSelect, className, disabled, children, recommended, variant = "primary" }: SelectableOptionProps) {
    const baseStyles =
        "rounded-xl border transition-all font-medium focus:outline-none cursor-pointer";
    const primarySelectedStyles = selected
        ? "bg-blue-primary text-white border-blue-primary shadow-md"
        : "bg-white text-gray-700 border-gray-300 hover:border-blue-primary";

    const lightSelectedStyles = selected
        ? "bg-blue-primary/10 text-blue-primary border-blue-primary"
        : "bg-white text-gray-700 border-gray-300 hover:border-blue-primary";

    const disabledStyles = disabled
        ? "opacity-50 cursor-not-allowed hover:border-gray-300"
        : "";

    const recommendedStyles = recommended
        ? "relative z-10"
        : "";

    return (
        <button
            type="button"
            className={cn(baseStyles, variant === "primary" ? primarySelectedStyles : lightSelectedStyles, disabledStyles, className, recommendedStyles)}
            onClick={onSelect}
            disabled={disabled}
        >
            {children}
            {
                recommended && (
                    <Badge variant="secondary" className="absolute top-0 right-0 translate-x-1/4 -translate-y-1/2 bg-red-500 text-white z-20">
                        Hot
                    </Badge>
                )
            }
        </button>
    )
}

