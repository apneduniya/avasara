"use client";

import * as React from "react";
import {
    ResponsiveDialog,
    ResponsiveDialogClose,
    ResponsiveDialogContent,
    ResponsiveDialogDescription,
    ResponsiveDialogFooter,
    ResponsiveDialogHeader,
    ResponsiveDialogTitle,
    ResponsiveDialogTrigger,
} from "@/components/ui/responsive-dialog";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { CheckIcon, CopyIcon, ShareIcon } from "lucide-react";
import useMediaQuery from "@/hooks/use-media-query";
import {
    TwitterShareButton,
    TwitterIcon,
    LinkedinShareButton,
    LinkedinIcon,
    WhatsappShareButton,
    WhatsappIcon,
    TelegramShareButton,
    TelegramIcon,
    RedditShareButton,
    RedditIcon,
    EmailShareButton,
    EmailIcon,
} from "next-share";
import { toast } from "sonner";
import { IOpportunity, ISingleOpportunity } from "@/types/opportunities";
import posthog from "posthog-js";
import { useAuth } from "@/hooks/use-auth";


interface ShareDialogProps {
    url: string;
    opportunity: IOpportunity | ISingleOpportunity;
    trigger: React.ReactNode;
}

export function ShareDialog({ url, opportunity, trigger }: ShareDialogProps) {
    const { userId } = useAuth();
    const [open, setOpen] = React.useState(false);
    const [copied, setCopied] = React.useState(false);
    const [isSharing, setIsSharing] = React.useState(false);
    const isDesktop = useMediaQuery("(min-width: 768px)");

    // Append referral ID to the URL if user is logged in
    const referralUrl = React.useMemo(() => {
        if (!userId) return url;
        const separator = url.includes("?") ? "&" : "?";
        return `${url}${separator}ref=${userId}`;
    }, [url, userId]);

    const handleCopy = () => {
        navigator.clipboard.writeText(referralUrl);
        setCopied(true);
        posthog.capture("opportunity_shared", {
            platform: "copy_link",
            opportunity_id: opportunity.id,
            url: referralUrl,
            referred_by: userId
        });
        toast.success("Link copied to clipboard");
        setTimeout(() => setCopied(false), 2000);
    };

    const handleShareClick = (platform: string) => {
        posthog.capture("opportunity_shared", {
            platform: platform,
            opportunity_id: opportunity.id,
            url: referralUrl,
            referred_by: userId
        });
    };

    const handleShareViaClick = async () => {
        setIsSharing(true);
        posthog.capture("opportunity_shared", {
            platform: "share_via",
            opportunity_id: opportunity.id,
            url: referralUrl,
            referred_by: userId
        });

        if (!navigator.share) {
            // Fallback: Copy to clipboard if Web Share API not supported
            await navigator.clipboard.writeText(referralUrl);
            toast.success("Link copied to clipboard (Web Share not supported)");
            setIsSharing(false);
            return;
        }

        try {
            const result = await navigator.share({
                title: opportunity.title,
                text: `Check out this opportunity: ${opportunity.title}`,
                url: referralUrl,
            });
            // Share successful - navigator.share() returns undefined on success
        } catch (error: any) {
            // Handle different error types
            if (error.name === 'AbortError') {
                // User cancelled the share - this is normal, don't show error
                return;
            }
            console.error('Error sharing:', error);
            toast.error("Failed to share. Link copied to clipboard instead.");
            // Fallback to clipboard
            await navigator.clipboard.writeText(referralUrl);
        } finally {
            setIsSharing(false);
        }
    }

    const shareContent = (
        <div className="grid gap-6 py-4">
            <div className="flex flex-wrap gap-4 justify-center">
                <div onClick={() => handleShareClick("whatsapp")}>
                    <WhatsappShareButton url={referralUrl} title={opportunity.title} separator=": ">
                        <WhatsappIcon size={52} className="rounded-lg" />
                    </WhatsappShareButton>
                </div>
                <div onClick={() => handleShareClick("twitter")}>
                    <TwitterShareButton url={referralUrl} title={`${opportunity.title} @useavasara`}>
                        <TwitterIcon size={52} className="rounded-lg" />
                    </TwitterShareButton>
                </div>
                <div onClick={() => handleShareClick("linkedin")}>
                    <LinkedinShareButton url={referralUrl}>
                        <LinkedinIcon size={52} className="rounded-lg" />
                    </LinkedinShareButton>
                </div>
                <div onClick={() => handleShareClick("telegram")}>
                    <TelegramShareButton url={referralUrl} title={opportunity.title}>
                        <TelegramIcon size={52} className="rounded-lg" />
                    </TelegramShareButton>
                </div>
                <ShareViaButton />
            </div>

            <div className="grid gap-2">
                <Label htmlFor="link" className="text-xs font-medium text-slate-500">
                    Copy Link
                </Label>
                <div className="flex items-center gap-2">
                    <Input
                        id="link"
                        value={referralUrl}
                        readOnly
                        className="h-9 text-xs bg-slate-50 border-slate-200"
                    />
                    <Button
                        size="sm"
                        variant="outline"
                        className="h-9 px-3 shrink-0 cursor-pointer"
                        onClick={handleCopy}
                    >
                        {copied ? (
                            <CheckIcon className="h-4 w-4 text-green-600" />
                        ) : (
                            <CopyIcon className="h-4 w-4" />
                        )}
                    </Button>
                </div>
            </div>
        </div>
    );


    function ShareViaButton() {
        return (
            <div
                onClick={() => handleShareViaClick()}
                className={`cursor-pointer ${isSharing ? 'opacity-50' : ''}`}
                role="button"
                tabIndex={0}
                aria-label="Share via device options"
                aria-disabled={isSharing}
                onKeyDown={(e) => {
                    if ((e.key === 'Enter' || e.key === ' ') && !isSharing) {
                        e.preventDefault();
                        handleShareViaClick();
                    }
                }}
            >
                <div className={`flex items-center justify-center p-4 rounded-lg border border-slate-200 bg-slate-50 hover:bg-slate-100 transition-colors ${isSharing ? 'animate-pulse' : ''}`}>
                    <ShareIcon size={18} className="text-slate-600" />
                </div>
            </div>
        );
    }

    return (
        <ResponsiveDialog open={open} onOpenChange={setOpen}>
            <ResponsiveDialogTrigger asChild>{trigger}</ResponsiveDialogTrigger>
            <ResponsiveDialogContent>
                <ResponsiveDialogHeader className="text-left">
                    <ResponsiveDialogTitle>Share Opportunity</ResponsiveDialogTitle>
                    <ResponsiveDialogDescription>
                        Share this opportunity with your network via social media or copy the link directly.
                    </ResponsiveDialogDescription>
                </ResponsiveDialogHeader>
                <div className="px-4 sm:px-0">
                    {shareContent}
                </div>
                {!isDesktop && (
                    <ResponsiveDialogFooter className="pt-2">
                        <ResponsiveDialogClose asChild>
                            <Button variant="outline">Close</Button>
                        </ResponsiveDialogClose>
                    </ResponsiveDialogFooter>
                )}
            </ResponsiveDialogContent>
        </ResponsiveDialog>
    );
}


