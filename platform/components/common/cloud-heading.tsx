import cloudLeft from "@/public/assets/images/cloud-left.svg";
import cloudRight from "@/public/assets/images/cloud-right.svg";
import { cn } from "@/lib/utils";
import Image from "next/image";

export default function CloudHeading({
  children,
  className,
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <>
      <div
        className={cn(
          "md:w-[689px] w-[480px] md:h-[190px] h-[160px] flex items-end justify-center relative",
          className,
        )}
      >
        <div className="md:w-[647.32px] w-[380px] md:h-[209.64px] h-[180px] flex items-center justify-center relative z-0 select-none">
          <Image
            src={cloudLeft}
            alt="cloud-left"
            className="w-full h-full -rotate-12"
          />
          <Image
            src={cloudRight}
            alt="cloud-right"
            className="w-full h-full ml-[-120px] rotate-4"
          />
        </div>
        <div className="md:text-5xl text-3xl font-black text-center text-black absolute z-10 md:w-[689px] w-[500px]">
          {children}
        </div>
      </div>
    </>
  );
}
