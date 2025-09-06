import FeaturesCard from "@/components/common/cards/features";
import IphoneStackNotifications from "@/components/common/iphone/stack-notifications";
import { featuresData } from "@/data/features";
import AvailablePlatformMarquee from "@/components/common/marquee/available-platform-marquee";


export default function FeaturesSection() {
    return (
        <>
            <section id="features" className="w-full h-full grid xl:grid-cols-2 grid-cols-1 gap-10 md:px-32 px-8">
                {featuresData
                    .map((feature) => (
                        <FeaturesCard
                            key={feature.id}
                            className={feature.className}
                            title={feature.title}
                            titleColor={feature.titleColor}
                            description={feature.description}
                            descriptionColor={feature.descriptionColor}
                        >
                            {feature.id === "instant-alerts" && (
                                <div className="w-full h-full flex items-center justify-center my-10 sm:scale-125">
                                    <IphoneStackNotifications />
                                </div>
                            )}
                            {feature.id !== "instant-alerts" && (
                                <div className="w-full h-full flex items-center justify-center my-10">
                                    <AvailablePlatformMarquee />
                                </div>
                            )}
                        </FeaturesCard>
                    ))}
            </section>
        </>
    );
}


