"use client";

import { useAuth } from "@/hooks/use-auth";
import PrimaryButton from "@/components/common/buttons/primary";


export default function DashboardPage() {
    const { user, userId, logout } = useAuth();

    return (
        <>
            <p>User ID: <span className="text-blue-primary">{userId}</span></p>
            <p>User Name: <span className="text-blue-primary">{user?.name}</span></p>
            <p>User Email: <span className="text-blue-primary">{user?.email}</span></p>
            <p>User Image: <span className="text-blue-primary">{user?.image}</span></p>
            <p>User Email Verified: <span className="text-blue-primary">{String(user?.emailVerified)}</span></p>
            <p>User Onboarding Completed: <span className="text-blue-primary">{String(user?.onboarding_status)}</span></p>
            <p>User Professional Status: <span className="text-blue-primary">{user?.professional_status}</span></p>
            <p>User Key Skills: <span className="text-blue-primary">{user?.key_skills.join(", ")}</span></p>
            <p>User Language: <span className="text-blue-primary">{user?.language}</span></p>
            <p>User LinkedIn URL: <span className="text-blue-primary">{user?.linkedin_url}</span></p>
            <p>User Twitter URL: <span className="text-blue-primary">{user?.twitter_url}</span></p>
            <p>User Portfolio Link: <span className="text-blue-primary">{user?.portfolio_link}</span></p>
            <p>User Additional Information: <span className="text-blue-primary">{user?.additional_information}</span></p>
            <p>User Opportunity Delivery Channel: <span className="text-blue-primary">{user?.opportunity_delivery_channel.is_telegram ? "Telegram" : "Email"}</span></p>
            <p>User Opportunity Delivery Channel Telegram Username: <span className="text-blue-primary">{user?.opportunity_delivery_channel.telegram_username}</span></p>
            <p>User Opportunity Delivery Channel Mail: <span className="text-blue-primary">{user?.opportunity_delivery_channel.is_mail ? "Yes" : "No"}</span></p>
            <p>User Status: <span className="text-blue-primary">{user?.status}</span></p>
            <p>User Onboarding Status: <span className="text-blue-primary">{String(user?.onboarding_status)}</span></p>

            <PrimaryButton onClick={logout} className="mt-4">Logout</PrimaryButton>
        </>
    );
}


