'use client';

import { useSearchParams } from "next/navigation";
import Link from "next/link";

import StatusSection from "@/components/sections/status";
import basicInfo from "@/data/basic.json";


export default function RegisterPage() {
    const searchParams = useSearchParams();
    const inviteCode = searchParams.get("invite_code");
    const secondStep = searchParams.get("second_step") === "true" ? true : false;


    return (
        <>
            {
                inviteCode? (
                    <>
                    </>
                ) : (
                    <StatusSection title="Invalid Invite Code" success={false}>
                        <p>Invite code is invalid or expired</p>
                        <p>You can DM <Link target="_blank" rel="noopener noreferrer" href={basicInfo.socials.twitter} className="text-blue-primary">{basicInfo.socials.twitter_handle}</Link> to get a new invite code.</p>
                    </StatusSection>
                )
            }
        </>
    )
}


