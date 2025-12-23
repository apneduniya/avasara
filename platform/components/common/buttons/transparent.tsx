import { cn } from "@/lib/utils";
import { MouseEventHandler } from "react";

interface TransparentButtonProps {
  children: React.ReactNode;
  className?: string;
  onClick?: MouseEventHandler<HTMLButtonElement>;
}

export default function TransparentButton({
  children,
  onClick,
  className = "",
}: TransparentButtonProps) {
  return (
    <button
      className={cn(
        "bg-transparent text-gray-700 hover:bg-gray-100 transition-colors px-4 py-2 rounded-lg select-none cursor-pointer flex items-center gap-2",
        className,
      )}
      onClick={onClick}
    >
      {children}
    </button>
  );
}
