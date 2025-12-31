import { NextRequest, NextResponse } from "next/server";
import { dashboardProtectedSlugs } from "@/data/protected-slugs";
import { auth } from "@/lib/auth";

/**
 * Lightweight middleware proxy for protected routes
 */
export async function proxy(req: NextRequest) {
  const { pathname } = req.nextUrl;

  const isProtected = dashboardProtectedSlugs.some((slug) =>
    pathname.startsWith(slug),
  );
  if (!isProtected) return NextResponse.next();

  try {
    // Direct session check - no HTTP calls needed
    const session = await auth.api.getSession({
      headers: req.headers,
    });

    if (!session?.user?.id) {
      const url = req.nextUrl.clone();
      url.pathname = "/auth";
      url.searchParams.set("redirect_to", pathname);
      return NextResponse.redirect(url);
    }

    // Let client-side handle onboarding checks (already done via useAuth hook)
    // This keeps middleware fast and avoids blocking on external API calls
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
