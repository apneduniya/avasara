import { constructMetaData } from "@/utils/create-metadata";
import { Metadata } from "next";

export const metadata: Metadata = constructMetaData({
    title: "Sign in to Avasara",
});

export default function AuthLayout({ children }: { children: React.ReactNode }) {
    return (
        <>
            {children}
        </>
    );
}


