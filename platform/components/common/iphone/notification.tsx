import Image from "next/image";
import platformLogoData from "@/data/platform-logo.json";
import truncateString from "@/utils/truncate-string";
import relativeTimeString from "@/utils/relative-time";


interface IphoneNotificationProps {
    title: string;
    description: string;
    platform: string;
    timestamp: Date;
}


export default function IphoneNotification({ title, description, platform, timestamp }: IphoneNotificationProps) {
    return (
        <>
            <div className="w-[411px] rounded-2xl h-full flex gap-2 p-2 pr-3 bg-white/80 backdrop-blur-xl">
                <div className="w-[38px] h-[38px] flex items-center justify-center relative z-10">
                    <Image
                        src={platformLogoData[platform.toLowerCase() as keyof typeof platformLogoData]}
                        alt={platform}
                        width={38}
                        height={38}
                        className="rounded-[9999px] select-none"
                    />
                    <Image
                        src={platformLogoData.telegram}
                        alt="Telegram"
                        width={16}
                        height={16}
                        className="w-4 h-4 object-cover rounded-full absolute bottom-0 right-0 select-none"
                    />
                </div>
                <div className="flex flex-col w-full h-full">
                    <div className="flex justify-between">
                        <p className="text-sm font-semibold font-open-sans text-[#222222]">{truncateString(title, 28)}</p>
                        <p className="text-sm font-open-sans text-[#3F3F3F]">{relativeTimeString(timestamp)}</p>
                    </div>
                    <p className="text-sm font-open-sans text-[#3F3F3F]">{truncateString(description, 40)}</p>
                </div>
            </div>
        </>
    );
}
