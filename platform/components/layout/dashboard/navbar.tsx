import LogoWithText from "@/components/common/logo/logo-with-text";
import TransparentButton from "@/components/common/buttons/transparent";
import { CircleQuestionMarkIcon } from "lucide-react";
import ProfileNavDropdownMenu from "@/components/common/profile/nav-dropdown-menu";
import Link from "next/link";


export default function DashboardNavbar() {
    return (
        <>
            <nav className="sticky top-0 z-50 bg-white border-b border-gray-200 w-full">
                <div className="p-2 lg:px-6 max-w-7xl mx-auto flex justify-between items-center">
                    <Link href="/dashboard">
                        <LogoWithText size="small" />
                    </Link>
                    <div className="flex items-center gap-4">
                        <TransparentButton>
                            <CircleQuestionMarkIcon className="w-4 h-4" />
                            Get help
                        </TransparentButton>
                        <ProfileNavDropdownMenu />
                    </div>
                </div>
            </nav>
        </>
    );
}


