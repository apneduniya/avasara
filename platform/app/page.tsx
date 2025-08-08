import HeroSection from "@/components/sections/hero";
import FeaturesSection from "@/components/sections/features";


export default function Home() {
    return (
        <>
            <div className="flex flex-col gap-32 w-full h-full px-40">
                <HeroSection />
                <FeaturesSection />
                <div className="min-h-dvh"></div>
            </div>
        </>
    );
}
