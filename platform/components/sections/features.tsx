import FeaturesCard from "@/components/common/cards/features";
import IphoneStackNotifications from "@/components/common/iphone/stack-notifications";
import { featuresData } from "@/data/features";
import AvailablePlatformMarquee from "@/components/common/marquee/available-platform-marquee";

export default function FeaturesSection() {
  return (
    <>
      <section
        id="features"
        className="w-full h-full grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6 sm:gap-8 lg:gap-10 overflow-hidden"
      >
        {featuresData.map((feature) => (
          <FeaturesCard
            key={feature.id}
            className={feature.className}
            title={feature.title}
            titleColor={feature.titleColor}
            description={feature.description}
            descriptionColor={feature.descriptionColor}
          >
            {feature.id === "instant-alerts" && (
              <div className="w-full h-full flex items-center justify-center my-6 sm:my-8 lg:my-10 scale-100 sm:scale-110 lg:scale-125 overflow-hidden">
                <IphoneStackNotifications />
              </div>
            )}
            {feature.id !== "instant-alerts" && (
              <div className="w-full h-full flex items-center justify-center my-6 sm:my-8 lg:my-10">
                <AvailablePlatformMarquee />
              </div>
            )}
          </FeaturesCard>
        ))}
      </section>
    </>
  );
}
