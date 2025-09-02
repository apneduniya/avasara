import { IPlatformLogo } from "@/types/common";
import Image from "next/image";

export default function PlatformCard({
  platform,
}: {
  platform: IPlatformLogo;
}) {
  return (
    <>
      <div className="rounded-2xl min-w-[280px] sm:min-w-[306px] p-3 sm:p-4 md:p-5 bg-white flex flex-col gap-2">
        <div className="flex items-center gap-2">
          <Image
            className="rounded"
            src={platform.logo}
            alt={platform.name}
            width={24}
            height={24}
          />
          <h1 className="text-sm sm:text-base leading-6 text-[#0c1937] font-bold capitalize">
            {platform.name}
          </h1>
        </div>
        <p className="text-sm sm:text-base text-[#6d6d6d] leading-6">
          {platform.description}
        </p>
      </div>
    </>
  );
}
