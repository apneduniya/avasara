import PillBanner from "@/components/common/banner/pill-banner";
import basicInfo from "@/data/basic.json";
import WaitlistForm from "@/components/common/form/waitlist-form";
import Link from "next/link";
import IphoneMockup from "@/components/common/iphone/mockup";
import CloudHeading from "@/components/common/cloud-heading";

export default function HeroSection() {
  return (
    <>
      <section id="hero" className="md:min-h-dvh w-full">
        <div className="w-full h-auto min-h-[40vh] md:h-2/5 flex flex-col items-center justify-end px-4 sm:px-6 md:px-0">
          <PillBanner title="Closed beta is live - we're rolling it out now!" />
          <div className="max-w-2xl mt-3 md:mt-5 flex flex-col items-center justify-center gap-4 md:gap-7 px-4 sm:px-0">
            <h1 className="text-3xl sm:text-4xl md:text-5xl lg:text-6xl text-center font-black leading-tight">
              {basicInfo.title}
            </h1>
            <p className="text-center text-gray-500 text-sm sm:text-base px-4 sm:px-0">
              {basicInfo.altDescription}
            </p>
          </div>
          <WaitlistForm className="mt-6 md:mt-9 w-full max-w-[700px] px-4 sm:px-0" />
          <Link
            href="#"
            className="mt-4 md:mt-5 cursor-pointer text-blue-primary text-sm"
          >
            I have an invite code →
          </Link>
        </div>
        {/* Iphone Mockup */}
        <div className="w-full h-auto min-h-[50vh] md:h-3/5 flex items-center justify-center px-4 sm:px-0 hidden md:flex mt-8 md:mt-12 lg:mt-16">
          <IphoneMockup />
        </div>
        {/* Cloud Heading below iPhone */}
        <div className="w-full flex justify-center px-4 sm:px-6 md:px-0 -mt-12 md:-mt-16 lg:-mt-20 xl:-mt-24">
          <CloudHeading>
            <h1 className="text-lg sm:text-xl md:text-2xl lg:text-3xl">
              Your opportunities
            </h1>
            <h1 className="text-lg sm:text-xl md:text-2xl lg:text-3xl text-blue-primary">
              On your DM
            </h1>
          </CloudHeading>
        </div>
      </section>
    </>
  );
}
