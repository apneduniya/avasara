'use client';

import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import Link from "next/link";

import { Alert, AlertTitle } from "@/components/ui/alert";
import StatusSection from "@/components/sections/status";
import Image from "next/image";
import GoogleSSO from "@/components/auth/google-sso";
import MicroCopy from "@/components/common/micro-copy";
import { useAuth } from "@/hooks/use-auth";
import Loading from "@/components/common/loading";
import ProfileBox from "@/components/common/profile/box";
import OnboardingForm from "@/components/common/form/onboarding-form";
import { InviteCodeService } from "@/services/invite-code";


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
    const [inviteCodeStatus, setInviteCodeStatus] = useState<{
        isValid: boolean | null;
        inviterUserId: string | null;
        error: string | null;
    }>({ isValid: null, inviterUserId: null, error: null });
    const [isValidatingInviteCode, setIsValidatingInviteCode] = useState(false);
    const showOnboarding = isAuthenticated && !isOnboardingCompleted;

    // Validate invite code if present (but don't block sign-in)
    // Validate when we have the invite code and user is authenticated (to use their email if code is email-restricted)
    useEffect(() => {
        if (!inviteCode || inviteCode.trim().length === 0) {
            // No invite code, allow sign-in
            setInviteCodeStatus({ isValid: null, inviterUserId: null, error: null });
            return;
        }

        // If user is not authenticated yet, wait for authentication
        // This ensures we can use their email if the code is email-restricted
        if (!isAuthenticated || isLoading) {
            return;
        }

        // Validate invite code
        const validateCode = async () => {
            setIsValidatingInviteCode(true);
            const inviteCodeService = new InviteCodeService();
            try {
                const response = await inviteCodeService.validateInviteCode(
                    inviteCode,
                    user?.email || undefined
                );

                if (response.success && response.data?.valid) {
                    // Valid invite code - store inviter_user_id and invite code
                    const inviterUserId = response.data.inviter_user_id || null;
                    setInviteCodeStatus({
                        isValid: true,
                        inviterUserId,
                        error: null,
                    });
                    
                    // Store in localStorage for onboarding and redemption
                    if (typeof window !== 'undefined') {
                        if (inviterUserId) {
                            localStorage.setItem('inviter_user_id', inviterUserId);
                        }
                        // Store invite code so we can redeem it after onboarding
                        localStorage.setItem('invite_code', inviteCode);
                    }
                } else {
                    // Invalid/expired/revoked invite code - show alert but allow sign-in
                    const errorMessage = response.data?.error || response.error || "Invalid or expired invite code";
                    setInviteCodeStatus({
                        isValid: false,
                        inviterUserId: null,
                        error: errorMessage,
                    });
                }
            } catch (error) {
                console.error("Error validating invite code:", error);
                setInviteCodeStatus({
                    isValid: false,
                    inviterUserId: null,
                    error: "Failed to validate invite code. You can still sign in.",
                });
            } finally {
                setIsValidatingInviteCode(false);
            }
        };

        validateCode();
    }, [inviteCode, isAuthenticated, isLoading, user?.email]);

    // Redirect already logged-in users who have completed onboarding
    useEffect(() => {
        if (isLoading) return;
        
        if (isAuthenticated && isOnboardingCompleted) {
            // User is already logged in and onboarded, redirect to dashboard or redirect_to
            const destination = redirectTo || "/dashboard";
            router.push(destination);
            return;
        }
        
        // Redirect authenticated users who haven't completed onboarding
        if (isAuthenticated && !isOnboardingCompleted) {
            router.replace("/onboarding");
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

    if (isLoading || isValidatingInviteCode) {
        return <Loading description={isValidatingInviteCode ? "Validating invite code" : "Verifying authentication"} />;
    }

    // If user is already authenticated and onboarded, show loading while redirecting
    if (isAuthenticated && isOnboardingCompleted) {
        return <Loading description="Redirecting to dashboard" />;
    }

    // If user is authenticated but hasn't completed onboarding, show loading while redirecting
    if (isAuthenticated && !isOnboardingCompleted) {
        return <Loading description="Redirecting to onboarding" />;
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
                                    invited_by_user_id={inviteCodeStatus.inviterUserId || (typeof window !== 'undefined' ? localStorage.getItem('inviter_user_id') : null)}
                                />
                            </div>
                        ) : ( /* User needs to complete SSO login (invite code is optional) */
                            <div className="w-full flex flex-col gap-8 items-center justify-center">
                                {/* Show success alert if invite code is valid */}
                                {showSuccessAlert && inviteCodeStatus.isValid === true && (
                                    <Alert variant="success" dismissible onDismiss={() => setShowSuccessAlert(false)} className="w-full">
                                        <AlertTitle>Invite verified — Welcome to early access!</AlertTitle>
                                    </Alert>
                                )}
                                
                                {/* Show warning alert if invite code is invalid/expired/revoked (but allow sign-in) */}
                                {showSuccessAlert && inviteCodeStatus.isValid === false && inviteCodeStatus.error && (
                                    <Alert variant="warning" dismissible onDismiss={() => setShowSuccessAlert(false)} className="w-full">
                                        <AlertTitle>Invite Code Issue</AlertTitle>
                                        <p className="text-sm">{inviteCodeStatus.error}</p>
                                        <p className="text-sm mt-2">You can still sign in to access the platform.</p>
                                    </Alert>
                                )}
                                
                                <div className="flex flex-col gap-4 items-center justify-center">
                                    <h1 className="font-extrabold text-6xl">Complete your access</h1>
                                    <p className="text-gray-500">You&apos;re joining 250+ opportunity hunters getting matched to perfect opportunities!</p>
                                </div>
                                <div className="flex flex-col gap-4 items-center justify-center">
                                    <GoogleSSO callbackURL={inviteCode ? `/auth?invite_code=${inviteCode}` : "/auth"} />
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


