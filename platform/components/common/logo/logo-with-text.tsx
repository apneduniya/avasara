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
          width={size === "small" ? 52 : size === "medium" ? 76 : 136}
          height={size === "small" ? 50 : size === "medium" ? 74 : 126}
          className={cn(
            size === "small"
              ? "w-[48px] h-[46px]"
              : size === "medium"
                ? "w-[68px] h-[66px]"
                : "w-[122px] h-[114px]",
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
