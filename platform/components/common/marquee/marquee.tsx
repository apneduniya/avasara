"use client";

import styles from "@/styles/marquee.module.css";
import { cn } from "@/lib/utils";


interface MarqueeProps {
    items: React.ReactNode[];
    className?: string;
    reverse?: boolean;
}

export default function Marquee({ items, className, reverse }: MarqueeProps) {
    const renderedItems = [...items, ...items];

    return (
        <div className={cn(styles.wrapper, className)}>
            <div className={cn(styles.track, reverse && styles.trackReverse)}>
                {renderedItems.map((item, index) => (
                    <div key={index} className={styles.item}>
                        {item}
                    </div>
                ))}
            </div>
        </div>
    )
}


