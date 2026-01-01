import { NextRequest, NextResponse } from "next/server";
import { dashboardProtectedSlugs } from "@/data/protected-slugs";
import { auth } from "@/lib/auth";

/**
 * Edge-optimized proxy for protected routes (Next.js 16+)
 * 
 * Performance optimizations:
 * - Early return for non-protected routes (fastest path, <1ms)
 * - Minimal dependencies (only auth check)
 * - Uses better-auth cookie cache (5min TTL) for fast session validation
 * - No onboarding check (handled client-side to avoid blocking)
 * - Simple error handling (fail fast to auth page)
 * 
 * Edge runtime constraints:
 * - Must complete in <25ms ideally
 * - No heavy operations (DB, external APIs)
 * - Minimal memory footprint
 */
export async function proxy(req: NextRequest) {
  const { pathname } = req.nextUrl;

  // Fast path: Early return for non-dashboard routes
  // This is the most common case and should be <1ms
  if (!pathname.startsWith("/dashboard")) {
    return NextResponse.next();
  }

  try {
    // Session check using better-auth's cookie cache
    // This is fast because:
    // 1. Cookie cache has 5min TTL (configured in auth.ts)
    // 2. No DB query needed if cache hit
    // 3. Direct header parsing (no HTTP calls)
    const session = await auth.api.getSession({
      headers: req.headers,
    });

    // If no session, redirect to auth with return path
    if (!session?.user?.id) {
      const url = req.nextUrl.clone();
      url.pathname = "/auth";
      url.searchParams.set("redirect_to", pathname);
      return NextResponse.redirect(url);
    }

    // Session valid - allow request through
    // Onboarding check is handled client-side (useAuth hook)
    // This keeps proxy fast and avoids blocking on backend API calls
    return NextResponse.next();
  } catch (error) {
    // Fail fast - redirect to auth on any error
    // This prevents edge function timeout and provides consistent UX
    const url = req.nextUrl.clone();
    url.pathname = "/auth";
    return NextResponse.redirect(url);
  }
}

export const config = {
  matcher: ["/dashboard/:path*"],
};
