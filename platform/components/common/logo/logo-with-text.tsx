import Image from "next/image";

import { cn } from "@/lib/utils";
import basicInfo from "@/data/basic.json";
import { MouseEventHandler } from "react";

interface LogoWithTextProps {
  className?: string;
  size?: "small" | "medium" | "large";
  onClick?: MouseEventHandler<HTMLDivElement>;
}

export default function LogoWithText({
  className = "",
  size = "medium",
  onClick,
}: LogoWithTextProps) {
  return (
    <>
      <div
        className={cn("flex items-center gap-2 select-none", className)}
        onClick={onClick}
      >
        <Image
          src={basicInfo.logo}
          alt={basicInfo.name}
          width={size === "small" ? 32 : size === "medium" ? 46 : 92}
          height={size === "small" ? 30 : size === "medium" ? 42 : 84}
          className={cn(
            size === "small"
              ? "w-[32px] h-[30px]"
              : size === "medium"
                ? "w-[46px] h-[42px]"
                : "w-[92px] h-[84px]",
          )}
          priority
          loading="eager"
          fetchPriority="high"
        />
        <span
          className={cn(
            "font-extrabold text-[#111111]",
            size === "small"
              ? "text-xl"
              : size === "medium"
                ? "text-2xl"
                : "text-3xl",
          )}
        >
          {basicInfo.name.toLowerCase()}
        </span>
      </div>
    </>
  );
}
