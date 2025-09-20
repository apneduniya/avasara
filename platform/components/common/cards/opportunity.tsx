import { Badge } from "@/components/ui/badge";
import { IOpportunity } from "@/types/opportunities";
import removeEmojis from "@/utils/remove-emojis";
import formatDeadline from "@/utils/format-deadline";
import getBadgeColorClasses from "@/utils/get-badge-color-classes";
import { MapPin, ExternalLink, CalendarIcon, ThumbsUpIcon, ThumbsDownIcon } from "lucide-react";
import ShadowBox from "@/components/common/shadow-box";
import PrimaryButton from "@/components/common/buttons/primary";
import Link from "next/link";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";


export default function OpportunityCard({ opportunity }: { opportunity: IOpportunity }) {
    return (
        <ShadowBox childrenClassName="p-0">
            <div className="w-full p-6">
                <div className="flex justify-between items-start mb-4">
                    <div className="flex-1">
                        <div className="flex items-center gap-2 mb-2">
                            <h3 className="text-[#0c1937] font-semibold text-lg leading-tight">
                                {removeEmojis(opportunity.title)}
                            </h3>
                        </div>
                        <div className="flex items-center gap-4 text-sm text-gray-600 mb-4">
                            <div className="flex items-center gap-1">
                                <Avatar className="w-5 h-5 rounded-lg">
                                    <AvatarImage src={opportunity.platform_logo.logo} alt={opportunity.platform_name}/>
                                    <AvatarFallback>
                                        {opportunity.platform_name.charAt(0).toUpperCase()}
                                    </AvatarFallback>
                                </Avatar>
                                <span className="text-sm font-medium">
                                    {opportunity.platform_name.charAt(0).toUpperCase() + opportunity.platform_name.slice(1)}
                                </span>
                            </div>
                            <Badge
                                variant="outline"
                                className={getBadgeColorClasses(opportunity.opportunity_type)}
                            >
                                {opportunity.opportunity_type.charAt(0).toUpperCase() + opportunity.opportunity_type.slice(1)}
                            </Badge>
                            <div className="flex items-center gap-1 text-gray-500">
                                <CalendarIcon className="w-4 h-4" />
                                <span>{formatDeadline(opportunity.deadline)}</span>
                            </div>
                            <div className="flex items-center gap-1 text-gray-500">
                                <MapPin className="w-4 h-4" />
                                <span>
                                    {opportunity.location ? opportunity.location.charAt(0).toUpperCase() + opportunity.location.slice(1) : ""}
                                </span>
                            </div>
                        </div>
                    </div>
                    <div className="text-right">
                        <span className="text-xl font-bold text-[#0c1937]">{opportunity.reward_amount} {opportunity.currency}</span>
                    </div>
                </div>

                <p className="text-gray-700 text-sm leading-relaxed mb-6">
                    {opportunity.description}
                </p>

                <div className="flex items-center justify-between w-full">
                    <div className="flex items-center gap-2">
                        <Link href={opportunity.know_more_link} target="_blank" rel="noopener noreferrer">
                            <PrimaryButton className="cursor-pointer flex items-center gap-2 px-4 py-2 min-h-fit rounded-lg">
                                <ExternalLink className="w-4 h-4" />
                                View
                            </PrimaryButton>
                        </Link>
                        <button className="bg-white hover:bg-gray-50 text-gray-700 px-4 py-2 rounded-lg text-sm font-medium flex items-center gap-2 border border-gray-200 transition-colors cursor-pointer">
                            <ThumbsUpIcon className="w-4 h-4" />
                            Like
                        </button>
                        <button className="bg-white hover:bg-gray-50 text-gray-700 px-4 py-2 rounded-lg text-sm font-medium flex items-center gap-2 border border-gray-200 transition-colors cursor-pointer">
                            <ThumbsDownIcon className="w-4 h-4" />
                            Dislike
                        </button>
                    </div>
                </div>
            </div>
        </ShadowBox>
    )
}


