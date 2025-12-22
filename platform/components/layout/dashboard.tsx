import Image from "next/image";
import Link from "next/link";
import basicInfo from "@/data/basic.json";
import links from "@/data/links.json";
import ProfileNavDropdownMenu from "@/components/common/profile/nav-dropdown-menu";
import { cn } from "@/lib/utils";


export default function DashboardOutlet({ children, className }: { children: React.ReactNode, className?: string }) {
    return (
        <>
            <div className="h-dvh w-dvw max-w-dvw max-h-dvh flex flex-col">
                <nav className="w-full px-16 py-4 flex flex-row items-center justify-between border border-gray-100">
                    <Link href="/dashboard">
                        <Image
                            src={basicInfo.logo}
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
                                <span className="">{link.label}</span>
                            </Link>
                        ))}
                    </div>
                    <ProfileNavDropdownMenu />
                </nav>
                <main className={cn("flex-1 overflow-y-auto flex flex-row justify-end", className)}>
                    {children}
                </main>
            </div>
        </>
    );
}


