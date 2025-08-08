"use client";

import styles from "@/styles/marquee.module.css";
import { cn } from "@/lib/utils";


interface MarqueeProps {
    items: React.ReactNode[];
    className?: string;
    reverse?: boolean;
}

export default function Marquee({ items, className, reverse }: MarqueeProps) {
    return (
        <div className={cn(styles.wrapper, className)}>
            {items.map((item, index) => (
                <div key={index} className={cn(reverse ? styles.reverseItem : styles.item)}>
                    {item}
                </div>
            ))}
        </div>
    )
}


