import { IFeatureCard } from "@/types/features";
import { IPlatformLogo } from "@/types/common";
import platformLogoData from "@/data/platform-logo.json";


export const featuresData: IFeatureCard[] = [
    {
        id: "instant-alerts",
        className: "bg-[#d7f4e4] col-span-2",
        title: "You get the alert. Instantly.",
        titleColor: "#003421",
        description: "The second it drops, it hits your inbox or feed. No more \"I missed it by a day.\" Get opportunities as easy as straight to your DM.",
        descriptionColor: "#003421",
    },
    // {
    //     id: "personalized-matching",
    //     className: "bg-[#fff2d7] col-span-2",
    //     title: "Only stuff that matches you",
    //     titleColor: "#7a5400",
    //     description: "We actively improve the algorithm, so you get what matters to you.",
    //     descriptionColor: "#7a5400",
    // },
    // {
    //     id: "built-for-everyone",
    //     className: "bg-[#c6d8ff] col-span-2",
    //     title: "Built for everyone",
    //     titleColor: "#0c1937",
    //     description: "Doesn't matter if you're 12 or 42 - students, side-hustlers, indie hackers - if you're hungry to build, this is built for you.",
    //     descriptionColor: "#0c1937",
    // },
    {
        id: "internet-opportunities",
        className: "bg-[#feeeec] col-span-2",
        title: "Opportunities from all over the internet",
        titleColor: "#741307",
        description: "Because not everything's on a job board. We go where others don't.",
        descriptionColor: "#741307",
    }
];


export const availablePlatformsMarqueeData: IPlatformLogo[] = [
    platformLogoData.x,
    platformLogoData.x,
    platformLogoData.x,
    platformLogoData.x,
    platformLogoData.x,
    platformLogoData.x,
    platformLogoData.x,
    platformLogoData.x,
    platformLogoData.x,
]


