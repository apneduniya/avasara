import { NextRequest, NextResponse } from "next/server";
import { auth } from "@/lib/auth";

/**
 * Server-side endpoint to get the session token from cookies
 * This is needed because better-auth stores the token in HTTP-only cookies
 * and doesn't expose it directly to the client
 */
export async function GET(req: NextRequest) {
    try {
        // Use better-auth's API to get session from cookies
        const session = await auth.api.getSession({
            headers: req.headers,
        });
        
        if (!session?.session?.token) {
            return NextResponse.json(
                { error: "No active session" },
                { status: 401 }
            );
        }
        
        // Return the session token
        return NextResponse.json({
            token: session.session.token,
            userId: session.user?.id,
        });
    } catch (error) {
        console.error("Error getting session token:", error);
        return NextResponse.json(
            { error: "Internal server error" },
            { status: 500 }
        );
    }
}

