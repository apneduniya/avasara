import Image from "next/image";
import platformLogoData from "@/data/platform-logo.json";
import truncateString from "@/utils/truncate-string";
import relativeTimeString from "@/utils/relative-time";
import { cn } from "@/lib/utils";
import { IPlatformLogo } from "@/types/common";


interface IphoneNotificationProps {
    title: string;
    description: string;
    platform: IPlatformLogo;
    timestamp: Date;
    className?: string;
    titleClassName?: string;
    descriptionClassName?: string;
    timestampClassName?: string;
}


export default function IphoneNotification({ title, description, platform, timestamp, className, titleClassName, descriptionClassName, timestampClassName }: IphoneNotificationProps) {
    return (
        <>
            <div className={cn("md:w-[411px] w-[360px] rounded-2xl h-fit flex gap-2 p-2 pr-3 bg-white/80 backdrop-blur-xl", className)}>
                <div className="md:w-[38px] w-[30px] md:h-[38px] h-[30px] flex items-center justify-center relative z-10">
                    <Image
                        src={platform.logo}
                        alt={platform.name}
                        width={38}
                        height={38}
                        className="rounded-[9999px] select-none md:w-[38px] w-[28px] md:h-[38px] h-[28px]"
                    />
                    <Image
                        src={platformLogoData.telegram.logo}
                        alt="Telegram"
                        width={16}
                        height={16}
                        className="md:w-4 md:h-4 w-3 h-3 object-cover rounded-full absolute bottom-0 right-0 select-none"
                    />
                </div>
                <div className="flex flex-col w-full h-full">
                    <div className="flex justify-between">
                        <p className={cn("md:text-sm text-xs font-semibold font-open-sans text-[#222222]", titleClassName)}>{truncateString(title, 28)}</p>
                        <p className={cn("md:text-sm text-xs font-open-sans text-[#3F3F3F]", timestampClassName)}>{relativeTimeString(timestamp)}</p>
                    </div>
                    <p className={cn("md:text-sm text-xs font-open-sans text-[#3F3F3F]", descriptionClassName)}>{truncateString(description, 38)}</p>
                </div>
            </div>
        </>
    );
}
