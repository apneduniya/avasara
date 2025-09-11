import Image from "next/image";

import basicInfo from "@/data/basic.json";
import MicroCopy from "@/components/common/micro-copy";
import logo from "@/public/assets/ava/logo.svg";


export default function Loading({ description = "Loading..." }: { description?: string }) {
    return (
        <>
            <div className="min-h-dvh flex items-center justify-center w-full">
                <div className="flex flex-col items-center justify-center gap-5">
                    <Image
                        src={logo}
                        alt={basicInfo.name}
                        width={80}
                        height={80}
                        className="w-20 h-20 animate-float"
                        priority
                        loading="eager"
                        fetchPriority="high"
                    />
                    <MicroCopy text={description} />
                </div>
            </div>
        </>
    );
}


