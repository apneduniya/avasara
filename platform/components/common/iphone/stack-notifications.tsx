/* eslint-disable react-hooks/exhaustive-deps */
"use client";

import { MockOpportunity, OpportunitiesService } from "@/services/opportunities";
import { useEffect, useState } from "react";
import IphoneNotification from "./notification";
import { cn } from "@/lib/utils";
import platformLogoData from "@/data/platform-logo.json";


export default function IphoneStackNotifications({ className }: { className?: string }) {
    const [latestOpportunity, setLatestOpportunity] = useState<MockOpportunity>();
    const opportunityService = new OpportunitiesService();

    useEffect(() => {
        const fetchOpportunities = async () => {
            const response = await opportunityService.getRealtimeOpportunities();
            if (response.success) {
                setLatestOpportunity(response.data?.[0]);
            }
        }

        fetchOpportunities();
    }, []);

    return (
        <div className={cn("md:!w-[359px] !w-[300px] relative flex items-center justify-center group", className)}>
            <IphoneNotification
                className="bg-white/50 backdrop-blur-2xl relative md:!w-[359px] !w-[300px] z-30"
                title={latestOpportunity?.title || "Design the UI for avasara"}
                description={latestOpportunity?.description || "We are looking for a UI/UX designer to design the UI for avasara. The designer should have a strong understanding of the user experience and the ability to create a design that is both functional and aesthetically pleasing."}
                platform={platformLogoData[latestOpportunity?.platform || "x"]}
                timestamp={latestOpportunity?.created_at ?? new Date()}
            />
            <IphoneNotification
                className="bg-white/50 backdrop-blur-[37.55px] p-[8.45px] pr-[13.14px] rounded-[15.02px] absolute top-2 left-3 md:!w-[337px] !w-[280px] z-20 group-hover:top-0 group-hover:left-0 md:group-hover:!w-[359px] group-hover:!w-[300px] transition-all duration-300"

                // title={latestOpportunity?.title || "dddd"}
                // description={latestOpportunity?.description || "ddddd"}
                platform={platformLogoData[latestOpportunity?.platform || "x"]}
                timestamp={latestOpportunity?.created_at ?? new Date()}
            />
            <IphoneNotification
                className="bg-white/50 backdrop-blur-[34.65px] p-[7.8px] pr-[12.13] rounded-[13.86px] absolute top-4 left-6 md:!w-[311px] !w-[250px] z-10 group-hover:top-0 group-hover:left-0 md:group-hover:!w-[359px] group-hover:!w-[300px] transition-all duration-300"

                // title={latestOpportunity?.title || "dddd"}
                // description={latestOpportunity?.description || "ddddd"}
                platform={platformLogoData[latestOpportunity?.platform || "x"]}
                timestamp={latestOpportunity?.created_at ?? new Date()}
            />
        </div>
    );
}


