/* eslint-disable react-hooks/exhaustive-deps */
"use client";

import { MockOpportunity, OpportunitiesService } from "@/services/opportunities";
import Image from "next/image";
import { useEffect, useMemo, useRef, useState } from "react";
import IphoneNotification from "./notification";
import { cn } from "@/lib/utils";
import platformLogoData from "@/data/platform-logo.json";
import styles from "@/styles/iphone-notification.module.css";
import useMediaQuery from "@/hooks/use-media-query";


export default function IphoneMockup({ className }: { className?: string }) {
    const [opportunities, setOpportunities] = useState<MockOpportunity[]>([]);
    const [visibleNotifications, setVisibleNotifications] = useState<MockOpportunity[]>([]);
    const pointerRef = useRef(0);
    const opportunityService = new OpportunitiesService();

    const isTablet = useMediaQuery("(max-width: 1024px)");


    const fallbackNotifications = useMemo<MockOpportunity[]>(() => ([
        {
            id: 0,
            title: "Proof of Skill Challenge",
            description: "Create a business review of a Solana project.",
            platform: "x",
            created_at: new Date(),
        },
        {
            id: 1,
            title: "New design brief",
            description: "Lead the UI sprint for avasara's launch flow.",
            platform: "telegram",
            created_at: new Date(),
        },
        {
            id: 2,
            title: "Growth copy task",
            description: "Craft a landing page narrative for creators.",
            platform: "superteam",
            created_at: new Date(),
        },
        {
            id: 3,
            title: "Analytics setup",
            description: "Instrument product analytics for the MVP.",
            platform: "karmahq",
            created_at: new Date(),
        },
        {
            id: 4,
            title: "Product QA",
            description: "Smoke test the latest build and log bugs.",
            platform: "x",
            created_at: new Date(),
        },
    ]), []);

    useEffect(() => {
        const fetchOpportunities = async () => {
            const response = await opportunityService.getRealtimeOpportunities();
            if (response.success) {
                setOpportunities((response.data ?? []).slice(0, 5));
            }
        }

        fetchOpportunities();
    }, []);

    const displayQueue = useMemo(
        () => (opportunities.length ? opportunities.slice(0, 5) : fallbackNotifications),
        [opportunities, fallbackNotifications]
    );

    useEffect(() => {
        if (displayQueue.length === 0) {
            return;
        }

        pointerRef.current = 0;
        setVisibleNotifications([]);

        const addNextNotification = () => {
            if (pointerRef.current < displayQueue.length) {
                const nextNotification = displayQueue[pointerRef.current];
                pointerRef.current += 1;
                setVisibleNotifications((prev) => [...prev, nextNotification]);
            }
        };

        // Add first notification immediately
        addNextNotification();

        // Add remaining notifications with delay
        const intervalId = setInterval(() => {
            if (pointerRef.current >= displayQueue.length) {
                clearInterval(intervalId);
            } else {
                addNextNotification();
            }
        }, 700);

        return () => clearInterval(intervalId);
    }, [displayQueue]);

    return (
        <>
            <div className={cn("w-full h-full flex items-center justify-center relative", className)}>
                <Image
                    src="/assets/hero/half-iphone-mockup.png"
                    alt="Iphone Mockup"
                    width={460}
                    height={491}
                    className="absolute inset-0 m-auto z-0 select-none md:w-[460px] w-[409px] md:h-[491px] h-[440px]"
                />
                <div className={cn("relative z-10 mt-4", styles.notificationStack)}>
                    {visibleNotifications.map((opportunity, index) => (
                        <div
                            key={`${opportunity.id}-${index}`}
                            className={styles.notificationCard}
                        >
                            <IphoneNotification
                                title={opportunity.title}
                                description={opportunity.description}
                                platform={platformLogoData[opportunity.platform]}
                                timestamp={new Date(opportunity.created_at)}
                                className="shadow-[0_10px_25px_-8px_rgba(0,0,0,0.25)]"
                            />
                        </div>
                    ))}
                    {pointerRef.current >= 5 && !isTablet && (
                        <div className={cn("absolute top-0 -right-80", styles.commentReveal)}>
                            <Image
                                src="/assets/images/iphone-mockup-handwritten-comment.svg"
                                alt="Iphone Mockup Handwritten Comment"
                                width={231}
                                height={94}
                            />
                        </div>
                    )}
                </div>
            </div>
        </>
    );
}


