"use client";

import styles from "@/styles/dot-pulse.module.css";
import { cn } from "@/lib/utils";

interface DotPulseProps {
  className?: string;
  color?: "white" | "dark" | "blue";
  size?: "small" | "medium" | "large";
  text?: string;
  showText?: boolean;
  order?: "left-to-right" | "right-to-left" | "center-out" | "center-in";
}

export default function DotPulse({
  className = "",
  color = "white",
  size = "medium",
  text = "Loading...",
  showText = false,
  order = "left-to-right",
}: DotPulseProps) {
  const getColorClass = () => {
    switch (color) {
      case "dark":
        return styles.dotPulseDark;
      case "blue":
        return styles.dotPulseBlue;
      default:
        return styles.dotPulse;
    }
  };

  const getSizeClass = () => {
    switch (size) {
      case "small":
        return styles.dotPulseSmall;
      case "large":
        return styles.dotPulseLarge;
      default:
        return styles.dotPulse;
    }
  };

  const getOrderClass = () => {
    switch (order) {
      case "left-to-right":
        return styles.dotPulseLeftToRight;
      case "right-to-left":
        return styles.dotPulseRightToLeft;
      case "center-out":
        return styles.dotPulseCenterOut;
      case "center-in":
        return styles.dotPulseCenterIn;
      default:
        return styles.dotPulse;
    }
  };

  return (
    <div className={cn("flex items-center gap-2", className)}>
      <div className={cn(getOrderClass(), getColorClass(), getSizeClass())}>
        <div className={styles.dot}></div>
      </div>
      {showText && text && (
        <span className="text-sm font-medium">{text}</span>
      )}
    </div>
  );
}
