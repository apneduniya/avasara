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
                <div className="w-full h-3/5 flex items-center justify-center relative">
                    <IphoneMockup />
                    <div className="absolute bottom-0 m-auto z-10 flex flex-col items-center justify-center">
                        <CloudHeading>
                            <h1>
                                Your opportunities
                            </h1>
                            <h1 className="text-blue-primary">
                                On your DM
                            </h1>
                        </CloudHeading>
                    </div>
                </div>
            </section>
        </>
    );
}


