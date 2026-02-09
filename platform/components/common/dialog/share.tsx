"use client";

import * as React from "react";
import {
    Dialog,
    DialogContent,
    DialogDescription,
    DialogHeader,
    DialogTitle,
    DialogTrigger,
} from "@/components/ui/dialog";
import {
    Drawer,
    DrawerClose,
    DrawerContent,
    DrawerDescription,
    DrawerFooter,
    DrawerHeader,
    DrawerTitle,
    DrawerTrigger,
} from "@/components/ui/drawer";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { CheckIcon, CopyIcon } from "lucide-react";
import { cn } from "@/lib/utils";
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


interface ShareDialogProps {
    url: string;
    opportunity: IOpportunity | ISingleOpportunity;
    trigger: React.ReactNode;
}

export function ShareDialog({ url, opportunity, trigger }: ShareDialogProps) {
    const [open, setOpen] = React.useState(false);
    const [copied, setCopied] = React.useState(false);
    const isDesktop = useMediaQuery("(min-width: 768px)");

    const handleCopy = () => {
        navigator.clipboard.writeText(url);
        setCopied(true);
        toast.success("Link copied to clipboard");
        setTimeout(() => setCopied(false), 2000);
    };

    const shareContent = (
        <div className="grid gap-6 py-4">
            <div className="flex flex-wrap gap-4 justify-center">
                <TwitterShareButton url={url} title={opportunity.title}>
                    <TwitterIcon size={52} className="rounded-lg" />
                </TwitterShareButton>
                <WhatsappShareButton url={url} title={opportunity.title} separator=":: ">
                    <WhatsappIcon size={52} className="rounded-lg" />
                </WhatsappShareButton>
                <LinkedinShareButton url={url}>
                    <LinkedinIcon size={52} className="rounded-lg" />
                </LinkedinShareButton>
                <TelegramShareButton url={url} title={opportunity.title}>
                    <TelegramIcon size={52} className="rounded-lg" />
                </TelegramShareButton>
                <RedditShareButton url={url} title={opportunity.title}>
                    <RedditIcon size={52} className="rounded-lg" />
                </RedditShareButton>
                <EmailShareButton url={url} subject={opportunity.title} body="Check out this opportunity:">
                    <EmailIcon size={52} className="rounded-lg" />
                </EmailShareButton>
            </div>

            <div className="grid gap-2">
                <Label htmlFor="link" className="text-xs font-medium text-slate-500">
                    Copy Link
                </Label>
                <div className="flex items-center gap-2">
                    <Input
                        id="link"
                        value={url}
                        readOnly
                        className="h-9 text-xs bg-slate-50 border-slate-200"
                    />
                    <Button
                        size="sm"
                        variant="outline"
                        className="h-9 px-3 shrink-0"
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

    if (isDesktop) {
        return (
            <Dialog open={open} onOpenChange={setOpen}>
                <DialogTrigger asChild>{trigger}</DialogTrigger>
                <DialogContent>
                    <DialogHeader>
                        <DialogTitle>Share Opportunity</DialogTitle>
                        <DialogDescription>
                            Share this opportunity with your network via social media or copy the link directly.
                        </DialogDescription>
                    </DialogHeader>
                    {shareContent}
                </DialogContent>
            </Dialog>
        );
    }

    return (
        <Drawer open={open} onOpenChange={setOpen}>
            <DrawerTrigger asChild>{trigger}</DrawerTrigger>
            <DrawerContent>
                <DrawerHeader className="text-left">
                    <DrawerTitle>Share Opportunity</DrawerTitle>
                    <DrawerDescription>
                        Share this opportunity with your network.
                    </DrawerDescription>
                </DrawerHeader>
                <div className="px-4 pb-4">
                    {shareContent}
                </div>
                <DrawerFooter className="pt-2">
                    <DrawerClose asChild>
                        <Button variant="outline">Close</Button>
                    </DrawerClose>
                </DrawerFooter>
            </DrawerContent>
        </Drawer>
    );
}
