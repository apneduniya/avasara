import Image from "next/image";
import Link from "next/link";
import basicInfo from "@/data/basic.json";
import links from "@/data/links.json";
import ProfileNavDropdownMenu from "@/components/common/profile/nav-dropdown-menu";
import { cn } from "@/lib/utils";


export default function DashboardOutlet({ children, className }: { children: React.ReactNode, className?: string }) {
    return (
        <>
            <div className="h-dvh w-dvw max-w-dvw max-h-dvh bg-black flex flex-col">
                <nav className="w-full px-10 py-8 flex flex-row items-center justify-between">
                    <Link href="/dashboard">
                        <Image
                            src={basicInfo.whiteLogo}
                            alt={basicInfo.name}
                            width={44.43}
                            height={41.94}
                            priority
                            loading="eager"
                            fetchPriority="high"
                        />
                    </Link>
                    <div className="flex flex-row items-center gap-12">
                        {links.dashboardLinks.map((link, index) => (
                            <Link key={index} href={link.href}>
                                <span className="text-white">{link.label}</span>
                            </Link>
                        ))}
                    </div>
                    <ProfileNavDropdownMenu />
                </nav>
                <main className={cn("flex-1 bg-white mx-4 mb-4 rounded-4xl overflow-y-auto flex flex-row justify-end", className)}>
                    {children}
                </main>
            </div>
        </>
    );
}


