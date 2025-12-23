import HeroSection from "@/components/sections/hero";
import FeaturesSection from "@/components/sections/features";
import FaqsSection from "@/components/sections/faqs";

import Navbar from "@/components/layout/navbar";
import Footer from "@/components/layout/footer";

export default function Home() {
    return (
        <>
            {/* Server-rendered privacy link for crawlers */}
            <div className="bg-gray-50 border-b border-gray-200 px-8 py-2 text-center text-xs">
                <a href="/privacy-policy.pdf" className="text-gray-600 hover:text-blue-primary underline">
                    Privacy Policy
                </a>
            </div>
            <Navbar />
            <div className="flex flex-col gap-32 w-full h-full">
                <HeroSection />
                <FeaturesSection />
                <FaqsSection />
            </div>
            <Footer />
        </>
    );
}
