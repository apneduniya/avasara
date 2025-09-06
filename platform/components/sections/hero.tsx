import PillBanner from "@/components/common/banner/pill-banner";
import basicInfo from "@/data/basic.json";
import WaitlistForm from "@/components/common/form/waitlist-form";
import IphoneMockup from "@/components/common/iphone/mockup";
import CloudHeading from "@/components/common/cloud-heading";

import { InviteCodeDialogContent } from "@/components/common/dialog/invite-code";
import { Dialog, DialogTrigger } from "@/components/ui/dialog";


export default function HeroSection() {
    return (
        <>
            <section id="hero" className="sm:h-[105dvh] w-full mt-8 md:mt-0">
                <div className="w-full sm:h-2/5 flex flex-col items-center justify-end md:px-40 sm:px-32 px-8">
                    <PillBanner title="Closed beta is live - we're rolling it out now!" />
                    <div className="max-w-2xl mt-5 flex flex-col items-center justify-center gap-7">
                        <h1 className="text-4xl md:text-5xl lg:text-6xl text-center font-black">
                            Let the opportunity <br /> find you
                        </h1>
                        <p className="text-center text-gray-500 text-sm md:text-base">
                            {basicInfo.altDescription}
                        </p>
                    </div>
                    <WaitlistForm className="mt-9 w-full max-w-[700px]" />
                    <Dialog>
                        <DialogTrigger asChild>
                            <span className="mt-5 cursor-pointer text-blue-primary text-sm">
                                I have an invite code →
                            </span>
                        </DialogTrigger>
                        <InviteCodeDialogContent />
                    </Dialog>
                </div>
                {/* Iphone Mockup */}
                <div className="w-full h-[550px] sm:h-3/5 flex items-center justify-center relative overflow-hidden">
                    <IphoneMockup />
                    <div className="absolute bottom-0 m-auto z-10 flex flex-col items-center justify-center">
                        <CloudHeading>
                            <h1 className="md:text-5xl text-3xl">
                                Your opportunities
                            </h1>
                            <h1 className="text-blue-primary md:text-5xl text-3xl">
                                On your DM
                            </h1>
                        </CloudHeading>
                    </div>
                </div>
            </section>
        </>
    );
}


