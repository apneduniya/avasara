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
          "w-full max-w-[689px] h-auto min-h-[140px] sm:min-h-[170px] lg:min-h-[220px] xl:min-h-[250px] 2xl:min-h-[280px] flex items-center justify-center relative",
          className
        )}
      >
        <div className="w-full max-w-[647.32px] h-auto min-h-[150px] sm:min-h-[190px] lg:min-h-[240px] xl:min-h-[270px] 2xl:min-h-[300px] flex items-center justify-center relative z-0 select-none">
          <Image
            src={cloudLeft}
            alt="cloud-left"
            className="w-full h-full -rotate-12"
          />
          <Image
            src={cloudRight}
            alt="cloud-right"
            className="w-full h-full ml-[-60px] sm:ml-[-90px] lg:ml-[-120px] rotate-4"
          />
        </div>
        <div className="absolute inset-0 flex items-center justify-center z-10 px-4">
          <div className="text-lg sm:text-xl md:text-2xl lg:text-3xl xl:text-4xl 2xl:text-5xl font-black text-center text-black leading-tight">
            {children}
          </div>
        </div>
      </div>
    </>
  );
}
