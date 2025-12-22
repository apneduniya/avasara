import { constructMetaData } from "@/utils/create-metadata";
import { Metadata } from "next";
import DashboardOutlet from "@/components/layout/dashboard";


export const metadata: Metadata = constructMetaData({
    title: "Dashboard - Avasara",
});

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
    return (
        <>
            <DashboardOutlet>
                {children}
            </DashboardOutlet>
        </>
    );
}


