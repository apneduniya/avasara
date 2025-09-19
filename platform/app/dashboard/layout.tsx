import { constructMetaData } from "@/utils/create-metadata";
import { Metadata } from "next";

export const metadata: Metadata = constructMetaData({
    title: "Dashboard - Avasara",
});

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
    return (
        <>
            {children}
        </>
    );
}


