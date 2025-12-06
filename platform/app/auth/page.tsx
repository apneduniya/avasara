'use client';

import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import Link from "next/link";

import { Alert, AlertTitle } from "@/components/ui/alert";
import StatusSection from "@/components/sections/status";
import basicInfo from "@/data/basic.json";
import Image from "next/image";
import GoogleSSO from "@/components/auth/google-sso";
import MicroCopy from "@/components/common/micro-copy";
import { useAuth } from "@/hooks/use-auth";
import Loading from "@/components/common/loading";
import ProfileBox from "@/components/common/profile/box";
import OnboardingForm from "@/components/common/form/onboarding-form";


export default function AuthPage() {
    return (
        <Suspense fallback={<Loading description="Preparing your access" />}>
            <AuthPageContent />
        </Suspense>
    );
}

function AuthPageContent() {
    const { user, userId, isAuthenticated, isLoading, isOnboardingCompleted } = useAuth();
    const router = useRouter();
    const searchParams = useSearchParams();
    const inviteCode = searchParams.get("invite_code");
    const redirectTo = searchParams.get("redirect_to");

    const [showSuccessAlert, setShowSuccessAlert] = useState(true);
    const isInviteCodeValid = inviteCode === "123456";
    const showOnboarding = isAuthenticated && !isOnboardingCompleted;

    // Redirect already logged-in users who have completed onboarding
    useEffect(() => {
        if (isLoading) return;
        
        if (isAuthenticated && isOnboardingCompleted) {
            // User is already logged in and onboarded, redirect to dashboard or redirect_to
            const destination = redirectTo || "/dashboard";
            router.push(destination);
            return;
        }
    }, [isAuthenticated, isOnboardingCompleted, isLoading, router, redirectTo]);

    // Redirect to dashboard after onboarding is completed
    useEffect(() => {
        if (!isOnboardingCompleted) return;
        
        const timeoutId = setTimeout(() => {
            const destination = redirectTo || "/dashboard";
            router.push(destination);
        }, 1000);

        return () => clearTimeout(timeoutId);
    }, [isOnboardingCompleted, router, redirectTo]);

    if (isLoading) return <Loading description="Verifying authentication" />;

    // If user is already authenticated and onboarded, show loading while redirecting
    if (isAuthenticated && isOnboardingCompleted) {
        return <Loading description="Redirecting to dashboard" />;
    }

    if ((!showOnboarding && !isOnboardingCompleted) && (!inviteCode || inviteCode.length === 0 || !isInviteCodeValid)) {
        return (
            <StatusSection title="Invalid Invite Code" success={false}>
                <p>Invite code is invalid or expired</p>
                <p>You can DM <Link target="_blank" rel="noopener noreferrer" href={basicInfo.socials.twitter} className="text-blue-primary">{basicInfo.socials.twitter_handle}</Link> to get a new invite code.</p>
            </StatusSection>
        );
    }

    if (isOnboardingCompleted) {
        return (
            <StatusSection title="Onboarding Completed" success={true}>
                <p>You have completed the onboarding process</p>
                <p>Redirecting you to the dashboard. Or you can click <Link href="/dashboard" className="text-blue-primary">here</Link>.</p>
            </StatusSection>
        );
    }

    return (
        <>
            <div className="w-full h-full grid grid-cols-1 lg:grid-cols-2 gap-8 items-center min-h-dvh p-4 md:p-6">
                <div className="flex items-center justify-center w-full px-5">
                    {
                        showOnboarding ? ( /* User has completed SSO login and now needs to answer few questions */
                            <div className="flex w-full flex-col gap-4">
                                <h1 className="font-extrabold text-6xl">Almost there!</h1>
                                <p className="text-gray-500">Just 3 quick questions to personalize your opportunity feed</p>
                                <ProfileBox
                                    image={user?.image ?? ""}
                                    name={user?.name ?? ""}
                                    email={user?.email ?? ""}
                                    emailVerified={user?.emailVerified ?? false}
                                    className="w-full max-w-96 mt-4"
                                />
                                <OnboardingForm
                                    className="w-full max-w-2xl mt-4"
                                    user_id={userId ?? ""}
                                    full_name={user?.name ?? ""}
                                    email={user?.email ?? ""}
                                />
                            </div>
                        ) : ( /* User has valid invite code but needs to complete SSO login */
                            <div className="w-full flex flex-col gap-8 items-center justify-center">
                                {showSuccessAlert && (
                                    <Alert variant="success" dismissible onDismiss={() => setShowSuccessAlert(false)} className="w-full">
                                        <AlertTitle>Invite verified — Welcome to early access!</AlertTitle>
                                    </Alert>
                                )}
                                <div className="flex flex-col gap-4 items-center justify-center">
                                    <h1 className="font-extrabold text-6xl">Complete your access</h1>
                                    <p className="text-gray-500">You&apos;re joining 250+ opportunity hunters getting matched to perfect opportunities!</p>
                                </div>
                                <div className="flex flex-col gap-4 items-center justify-center">
                                    <GoogleSSO callbackURL="/auth" />
                                    <MicroCopy text="Secure sign-in for instant opportunity notifications" />
                                </div>
                            </div>
                        )
                    }
                </div>
                <div className="hidden lg:flex items-center justify-center overflow-hidden px-5">
                    <Image src="/assets/register/visual-3.jpg" alt="Register Visual" width={668} height={934} className="object-cover rounded-3xl overflow-hidden select-none" />
                </div>
            </div>
        </>
    )
}


