import { IPlatformLogo } from "@/types/common";
import Image from "next/image";

export default function PlatformCard({
  platform,
}: {
  platform: IPlatformLogo;
}) {
  return (
    <>
      <div className="rounded-2xl min-w-[306px] xs:p-5 p-4 bg-white flex flex-col gap-2">
        <div className="flex items-center gap-2">
          <Image
            className="rounded xs:w-[24px] w-[20px] xs:h-[24px] h-[20px]"
            src={platform.logo}
            alt={platform.name}
            width={24}
            height={24}
          />
          <h1 className="xs:text-base text-sm leading-6 text-[#0c1937] font-bold capitalize">
            {platform.name}
          </h1>
        </div>
        <p className="xs:text-base text-sm text-[#6d6d6d] leading-6 max-w-[306px]">
          {platform.description}
        </p>
      </div>
    </>
  );
}
