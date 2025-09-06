import {
    DialogContent,
    DialogDescription,
    DialogHeader,
    DialogTitle,
} from "@/components/ui/dialog";

import basicInfo from "@/data/basic.json";

import InviteCodeForm from "../form/invite-code-form";
import Link from "next/link";


export function InviteCodeDialogContent() {
    return (
        <>
            <DialogContent>
                <DialogHeader>
                    <DialogTitle>Enter Your Invite Code</DialogTitle>
                    <DialogDescription className="text-left">
                        Access to Avasara is <strong>invite-only </strong>right now. If you have a code, drop it below to unlock your dashboard. <br />
                        Don&apos;t have one yet?
                        <Link href={basicInfo.socials.twitter} target="_blank" rel="noopener noreferrer" className="cursor-pointer text-blue-primary">
                            {" "}DM us on Twitter{" "}
                        </Link>
                         to request early access.
                    </DialogDescription>
                </DialogHeader>

                <InviteCodeForm className="w-full" />
            </DialogContent>
        </>
    )
}
