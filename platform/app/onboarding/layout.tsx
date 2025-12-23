import { constructMetaData } from "@/utils/create-metadata";
import { Metadata } from "next";

export const metadata: Metadata = constructMetaData({
    title: "Complete your onboarding - Avasara",
});

export default function OnboardingLayout({ children }: { children: React.ReactNode }) {
    return (
        <>
            {children}
        </>
    );
}


