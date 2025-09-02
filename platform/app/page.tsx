import HeroSection from "@/components/sections/hero";
import FeaturesSection from "@/components/sections/features";
import FaqsSection from "@/components/sections/faqs";
import Footer from "@/components/sections/footer";

export default function Home() {
  return (
    <>
      <div className="overflow-x-hidden flex flex-col gap-16 md:gap-24 lg:gap-32 w-full h-full px-4 sm:px-6 md:px-8 lg:px-16 xl:px-24 2xl:px-40 pb-8 md:pb-12 lg:pb-16">
        <HeroSection />
        <FeaturesSection />
        <FaqsSection />
      </div>
      <Footer />
    </>
  );
}
