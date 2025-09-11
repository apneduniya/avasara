import Image from "next/image";

import { cn } from "@/lib/utils";
import basicInfo from "@/data/basic.json";



export default function LogoWithText({ className = "" }: { className?: string }) {
    return (
        <>
            <div className={cn("flex items-center gap-2 select-none", className)}>
                <Image
                    src={basicInfo.logo}
                    alt={basicInfo.name}
                    width={46}
                    height={42}
                    className="w-[46px] h-[42px]"
                    priority
                    loading="eager"
                    fetchPriority="high"
                />
                <span className="text-2xl font-extrabold text-[#111111]">{basicInfo.name.toLowerCase()}</span>
            </div>
        </>
    )
}


