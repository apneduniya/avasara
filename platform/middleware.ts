import { NextRequest, NextResponse } from "next/server";
import { dashboardProtectedSlugs } from "@/data/protected-slugs";
import { BackendApiEndpoint } from "@/data/backend-api-endpoints";


export async function middleware(req: NextRequest) {
    const { pathname } = req.nextUrl;

    const isProtected = dashboardProtectedSlugs.some((slug) => pathname.startsWith(slug));
    if (!isProtected) return NextResponse.next();

    try {
        // Check Better Auth session using request origin
        const origin = req.nextUrl.origin;
        const userRes = await fetch(`${origin}/api/auth/get-session`, {
            headers: { cookie: req.headers.get("cookie") || "" },
            cache: "no-store",
        });
        const userJson = userRes.ok ? await userRes.json() : null;
        const userId = userJson?.user?.id;
        if (!userId) {
            const url = req.nextUrl.clone();
            url.pathname = "/auth";
            url.searchParams.set("redirect_to", pathname);
            return NextResponse.redirect(url);
        }

        // Check onboarding status via external backend
        const base = process.env.NEXT_PUBLIC_API_BASE_URL || "";
        const url = `${base}${BackendApiEndpoint.USERS_ONBOARDING_STATUS}?user_id=${encodeURIComponent(userId)}`;
        const onboardingRes = await fetch(url, { cache: "no-store" });
        if (!onboardingRes.ok) throw new Error("Failed to fetch onboarding status");
        const onboardingJson = await onboardingRes.json();
        const isOnboarded = Boolean(onboardingJson?.data);

        if (!isOnboarded) {
            const redirectUrl = req.nextUrl.clone();
            redirectUrl.pathname = "/auth";
            redirectUrl.searchParams.set("redirect_to", pathname);
            return NextResponse.redirect(redirectUrl);
        }

        return NextResponse.next();
    } catch {
        const url = req.nextUrl.clone();
        url.pathname = "/auth";
        return NextResponse.redirect(url);
    }
}

export const config = {
    matcher: ["/dashboard/:path*"],
};


