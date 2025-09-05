import HeroSection from "@/components/sections/hero";
import FeaturesSection from "@/components/sections/features";
import FaqsSection from "@/components/sections/faqs";

import Navbar from "@/components/layout/navbar";
import Footer from "@/components/layout/footer";

export default function Home() {
    return (
        <>
            <Navbar />
            <div className="flex flex-col gap-32 w-full h-full px-40">
                <HeroSection />
                <FeaturesSection />
                <FaqsSection />
            </div>
            <Footer />
        </>
    );
}
