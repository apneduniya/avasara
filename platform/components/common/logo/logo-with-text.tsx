import Image from "next/image";
import basicInfo from "@/data/basic.json";

import { cn } from "@/lib/utils";


export default function LogoWithText({ className = "" }: { className?: string }) {
    return (
        <>
            {/* <Image src="/assets/logo-with-text.png" alt="Logo with Text" width={224} height={58} className={cn("w-auto h-auto select-none", className)} /> */}
           <div className={cn("flex items-center gap-2 select-none", className)}>
           <Image src="/assets/logo.png" alt="Logo" width={46} height={42}/>
           <span className="text-2xl font-extrabold text-[#111111]">{basicInfo.name.toLowerCase()}</span>
           </div>
        </>
    )
}   


