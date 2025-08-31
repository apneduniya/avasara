import HeroSection from "@/components/sections/hero";
import FeaturesSection from "@/components/sections/features";
import FaqsSection from "@/components/sections/faqs";
import Footer from "@/components/sections/footer";

export default function Home() {
  return (
    <>
      <div className="flex flex-col gap-32 w-full h-full px-40 pb-16">
        <HeroSection />
        <FeaturesSection />
        <FaqsSection />
      </div>
      <Footer />
    </>
  );
}
