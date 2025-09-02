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

export default function IphoneNotification({
  title,
  description,
  platform,
  timestamp,
  className,
  titleClassName,
  descriptionClassName,
  timestampClassName,
}: IphoneNotificationProps) {
  return (
    <>
      <div
        className={cn(
          "w-full max-w-[411px] rounded-2xl h-fit flex gap-2 p-2 pr-3 bg-white/80 backdrop-blur-xl",
          className
        )}
      >
        <div className="w-8 h-8 sm:w-[38px] sm:h-[38px] flex items-center justify-center relative z-10 flex-shrink-0">
          <Image
            src={platform.logo}
            alt={platform.name}
            width={38}
            height={38}
            className="w-full h-full rounded-[9999px] select-none"
          />
          <Image
            src={platformLogoData.telegram.logo}
            alt="Telegram"
            width={16}
            height={16}
            className="w-3 h-3 sm:w-4 sm:h-4 object-cover rounded-full absolute bottom-0 right-0 select-none"
          />
        </div>
        <div className="flex flex-col w-full h-full min-w-0">
          <div className="flex justify-between items-start gap-2">
            <p
              className={cn(
                "text-xs sm:text-sm font-semibold font-open-sans text-[#222222] leading-tight",
                titleClassName
              )}
            >
              {truncateString(title, 28)}
            </p>
            <p
              className={cn(
                "text-xs sm:text-sm font-open-sans text-[#3F3F3F] flex-shrink-0",
                timestampClassName
              )}
            >
              {relativeTimeString(timestamp)}
            </p>
          </div>
          <p
            className={cn(
              "text-xs sm:text-sm font-open-sans text-[#3F3F3F] leading-tight",
              descriptionClassName
            )}
          >
            {truncateString(description, 40)}
          </p>
        </div>
      </div>
    </>
  );
}
