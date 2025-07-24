import PillBanner from "@/components/common/banner/pill-banner";
import basicInfo from "@/data/basic.json";
import WaitlistForm from "@/components/common/form/waitlist-form";
import Link from "next/link";


export default function HeroSection() {
    return (
        <>
            <section id="hero" className="h-dvh w-full">
                <div className="w-full h-2/5 flex flex-col items-center justify-end">
                    <PillBanner title="Closed beta is live - we're rolling it out now!" />
                    <div className="max-w-2xl mt-5 flex flex-col items-center justify-center gap-7">
                        <h1 className="text-6xl text-center font-black">
                            {basicInfo.title}
                        </h1>
                        <p className="text-center text-gray-500">
                            {basicInfo.altDescription}
                        </p>
                    </div>
                    <WaitlistForm className="mt-9 w-full max-w-[700px]" />
                    <Link href="#" className="mt-5 cursor-pointer text-[var(--blue-primary)] text-sm">
                        I have an invite code →
                    </Link>
                </div>
            </section>
        </>
    );
}


