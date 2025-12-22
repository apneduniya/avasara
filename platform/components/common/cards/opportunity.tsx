import { Badge } from "@/components/ui/badge";
import { IOpportunity } from "@/types/opportunities";
import removeEmojis from "@/utils/remove-emojis";
import formatDeadline from "@/utils/format-deadline";
import getBadgeColorClasses from "@/utils/get-badge-color-classes";
import { MapPin, CalendarIcon, ThumbsUpIcon, ThumbsDownIcon, ArrowUpIcon, EllipsisVerticalIcon } from "lucide-react";
import Link from "next/link";
import truncateString from "@/utils/truncate-string";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";



export default function OpportunityCard({ opportunity }: { opportunity: IOpportunity }) {
    return (
        <>
            <div className="w-full p-3 pb-6 flex gap-6 border-b border-gray-100">
                { /** Left Side */}
                <div>
                    <Avatar className="w-16 h-16 rounded select-none">
                        <AvatarImage src={opportunity.company_logo} alt={opportunity.company_name} />
                        <AvatarFallback className="rounded">{truncateString(opportunity.company_name, 2)}</AvatarFallback>
                    </Avatar>
                </div>
                { /** Middle Side */}
                <div className="flex flex-col justify-between gap-7">
                    { /** Title and Description */}
                    <div className="flex flex-col gap-2.5">
                        <h1 className="font-medium text-xl text-black">{removeEmojis(opportunity.title)}</h1>
                        <p className="font-light text-sm text-black">{opportunity.description}</p>
                    </div>
                    <div className="flex flex-row items-center gap-7">
                        { /** View Button */}
                        <Link href={opportunity.know_more_link} target="_blank" rel="noopener noreferrer">
                            <button className="bg-blue-primary text-white px-7 py-2.5 rounded-2xl flex items-center gap-1 cursor-pointer hover:bg-blue-primary/90 transition-colors">
                                <span className="text-sm">View</span>
                                <ArrowUpIcon className="w-4 h-4 rotate-45" />
                            </button>
                        </Link>
                        { /** Other Details */}
                        <div className="flex flex-row items-center gap-2">
                            <span className="font-light text-xs capitalize">{opportunity.company_name}</span>
                            <div className="h-0.5 w-0.5 bg-black rounded-full"></div>
                            <span className="font-light text-xs capitalize">{opportunity.opportunity_type}</span>
                            <div className="h-0.5 w-0.5 bg-black rounded-full"></div>
                            <CalendarIcon className="w-3 h-3 text-black" />
                            <span className="font-light text-xs text-black">{formatDeadline(opportunity.deadline)}</span>
                            <div className="h-0.5 w-0.5 bg-black rounded-full"></div>
                            <MapPin className="w-3 h-3 text-black" />
                            <span className="font-light text-xs text-black capitalize">{opportunity.location || "No location specified"}</span>
                        </div>
                    </div>
                </div>

                { /** Right Side */}
                <div className="w-fit flex-1 flex flex-col justify-between items-end">
                    <span className="text-xl text-green-600 whitespace-nowrap">{opportunity.formatted_reward_amount}</span>
                    <div className="w-fit flex flex-row gap-1">
                        <ThreeDotsMenu />
                        <LikeDislikeButtons />
                    </div>
                </div>
            </div>
        </>
    )
}


function ThreeDotsMenu() {
    return (
        <>
            <button className="cursor-pointer p-2 rounded-full h-8 w-8 bg-[#F0F0F0] flex items-center justify-center hover:bg-[#E0E0E0] transition-colors">
                <EllipsisVerticalIcon className="w-4 h-4 text-black rotate-90" />
            </button>
        </>
    )
}

function LikeDislikeButtons() {
    return (
        <>
            <div className="flex flex-row items-center gap-3.5 pl-3.5 bg-[#F0F0F0] rounded-2xl hover:bg-[#E0E0E0] transition-colors cursor-pointer relative z-10 [&:has(button:hover)]:bg-[#F0F0F0]">
                <ThumbsDownIcon className="w-4 h-4 text-black relative z-10" />
                <button className="cursor-pointer p-2 rounded-full h-8 w-8 bg-black text-white flex items-center justify-center hover:bg-black/90 transition-colors active:scale-95 relative z-20">
                    <ThumbsUpIcon className="w-4 h-4 text-white" />
                </button>
            </div>
        </>
    )
}


export function MiniOpportunityCard({ opportunity }: { opportunity: IOpportunity }) {
    return (
        <>
            <Link href={opportunity.know_more_link} target="_blank" rel="noopener noreferrer">
                <button className="w-full cursor-pointer">
                    <div className="w-full bg-[#FEEEEC] border border-[#1B1B1B]/[10.2%] rounded-4xl p-6 flex flex-col items-start gap-2.5">
                        <h1 className="text-sm text-black">{truncateString(removeEmojis(opportunity.title), 45)}</h1>
                        <div className="flex flex-row items-center gap-2">
                            <CalendarIcon className="w-2.5 h-2.5 text-[#741307]" />
                            <span className="text-xs text-[#741307]">{formatDeadline(opportunity.deadline)}</span>
                            <div className="h-0.5 w-0.5 bg-black rounded-full"></div>
                            <span className="font-light text-xs capitalize">{opportunity.opportunity_type}</span>
                            <div className="h-0.5 w-0.5 bg-black rounded-full"></div>
                            <MapPin className="w-2.5 h-2.5 text-black" />
                            <span className="font-light text-xs text-black capitalize">{truncateString(opportunity.location || "No location specified", 15)}</span>
                        </div>
                    </div>
                </button>
            </Link>
        </>
    )
}


