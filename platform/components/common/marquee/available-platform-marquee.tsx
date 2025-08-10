import { availablePlatformsMarqueeData } from "@/data/features";
import Marquee from "@/components/common/marquee/marquee";
import PlatformCard from "@/components/common/cards/platform";


export default function AvailablePlatformMarquee() {
    return (
        <div className="flex flex-col gap-4 w-full">
            <Marquee className="gap-4" items={availablePlatformsMarqueeData.map((platform) => (
                <PlatformCard key={platform.name} platform={platform} />
            ))} />
        </div>
    )
}



