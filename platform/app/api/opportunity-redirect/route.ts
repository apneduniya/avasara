import { NextRequest, NextResponse } from "next/server";
import { auth } from "@/lib/auth";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL;


export async function GET(req: NextRequest) {
  const slug = req.nextUrl.searchParams.get("slug");
  const redirectTo = req.nextUrl.searchParams.get("redirect_to");

  if (!slug || !API_BASE) {
    return NextResponse.json({ error: "Bad request" }, { status: 400 });
  }

  try {
    const session = await auth.api.getSession({ headers: req.headers });
    const headers: Record<string, string> = {
      "Content-Type": "application/json",
    };
    if (session?.session?.token) {
      headers.Authorization = `Bearer ${session.session.token}`;
    }
    if (session?.user?.id) {
      headers["X-User-ID"] = session.user.id;
    }

    const res = await fetch(`${API_BASE}/opportunities/${slug}/click`, {
      headers,
      cache: "no-store",
    });

    if (!res.ok) {
      return NextResponse.json({ error: "Opportunity not found" }, { status: res.status });
    }

    const data = await res.json().catch(() => ({}));
    const redirectUrl = data?.data?.redirect_url;

    if (!redirectUrl) {
      return NextResponse.json({ error: "No redirect URL" }, { status: 400 });
    }

    const target =
      data?.success !== false
        ? redirectUrl
        : `${redirectUrl}${redirectTo ? `?redirect_to=${encodeURIComponent(redirectTo)}` : ""}`;

    return NextResponse.redirect(target);
  } catch (e) {
    console.error("Opportunity redirect error:", e);
    return NextResponse.json({ error: "Redirect failed" }, { status: 500 });
  }
}
