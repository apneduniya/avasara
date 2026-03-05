import HeroSection from "@/components/sections/hero";
import FeaturesSection from "@/components/sections/features";
import FaqsSection from "@/components/sections/faqs";
import { FAQSchema } from "@/components/seo/faq-schema";
import { OrganizationSchema } from "@/components/seo/organization-schema";
import { WebApplicationSchema } from "@/components/seo/web-application-schema";

import Navbar from "@/components/layout/navbar";
import Footer from "@/components/layout/footer";

export default function Home() {
  return (
    <>
      <OrganizationSchema />
      <WebApplicationSchema />
      <FAQSchema />
      <Navbar />
      <main className="flex flex-col gap-32 w-full h-full">
        <HeroSection />
        <FeaturesSection />
        <FaqsSection />
      </main>
      <Footer />
    </>
  );
}
