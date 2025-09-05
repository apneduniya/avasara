/* eslint-disable react-hooks/exhaustive-deps */
"use client";

import { MockOpportunity, OpportunitiesService } from "@/services/opportunities";
import Image from "next/image";
import { useEffect, useState } from "react";
import IphoneNotification from "./notification";
import { cn } from "@/lib/utils";
import platformLogoData from "@/data/platform-logo.json";


export default function IphoneMockup({ className }: { className?: string }) {
    const [opportunities, setOpportunities] = useState<MockOpportunity[]>([]);
    const opportunityService = new OpportunitiesService();

    useEffect(() => {
        const fetchOpportunities = async () => {
            const response = await opportunityService.getRealtimeOpportunities();
            if (response.success) {
                setOpportunities(response.data ?? []);
            }
        }

        fetchOpportunities();
    }, []);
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
                <div className="relative z-10 flex flex-col items-center gap-4 mt-4">
                    {opportunities.map((opportunity) => (
                        <IphoneNotification
                            key={opportunity.id}
                            title={opportunity.title}
                            description={opportunity.description}
                            platform={platformLogoData[opportunity.platform]}
                            timestamp={new Date(opportunity.created_at)}
                        />
                    ))}
                </div>
            </div>
        </>
    );
}


