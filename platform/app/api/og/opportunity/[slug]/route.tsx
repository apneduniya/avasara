import { ImageResponse } from "next/og";
import { NextRequest } from "next/server";

export const runtime = "edge";

export async function GET(
  request: NextRequest,
  { params }: { params: Promise<{ slug: string }> }
) {
  try {
    const { slug } = await params;
    const baseUrl = process.env.NEXT_PUBLIC_APP_URL || "https://useavasara.com";
    
    // Fetch opportunity data
    const apiUrl = process.env.NEXT_PUBLIC_API_BASE_URL;
    if (!apiUrl) {
      throw new Error("API_BASE_URL not configured");
    }

    const response = await fetch(`${apiUrl}/opportunities/${slug}`, {
      headers: {
        "Content-Type": "application/json",
      },
      next: { revalidate: 3600 }, // Cache for 1 hour
    });

    if (!response.ok) {
      return new Response("Opportunity not found", { status: 404 });
    }

    const data = await response.json();
    const opportunity = data.data;

    if (!opportunity) {
      return new Response("Opportunity not found", { status: 404 });
    }

    // Format reward amount
    const rewardText = opportunity.reward_amount
      ? `${opportunity.currency?.toUpperCase() || "USD"} ${opportunity.reward_amount.toLocaleString()}`
      : "See details";

    // Format deadline
    const deadline = new Date(opportunity.deadline);
    const deadlineText = deadline.toLocaleDateString("en-US", {
      month: "short",
      day: "numeric",
      year: "numeric",
    });

    // Truncate title and description for OG image
    const title = opportunity.title.length > 60
      ? opportunity.title.substring(0, 57) + "..."
      : opportunity.title;
    
    const description = opportunity.description.length > 120
      ? opportunity.description.substring(0, 117) + "..."
      : opportunity.description;

    return new ImageResponse(
      (
        <div
          style={{
            height: "100%",
            width: "100%",
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            justifyContent: "center",
            backgroundColor: "#ffffff",
            backgroundImage: "linear-gradient(to bottom, #f8fafc 0%, #ffffff 100%)",
          }}
        >
          {/* Main Container */}
          <div
            style={{
              display: "flex",
              flexDirection: "column",
              width: "100%",
              height: "100%",
              padding: "60px 80px",
              justifyContent: "space-between",
            }}
          >
            {/* Header */}
            <div
              style={{
                display: "flex",
                flexDirection: "row",
                alignItems: "center",
                justifyContent: "space-between",
                width: "100%",
              }}
            >
              <div
                style={{
                  display: "flex",
                  flexDirection: "row",
                  alignItems: "center",
                  gap: "16px",
                }}
              >
                <div
                  style={{
                    width: "48px",
                    height: "48px",
                    borderRadius: "12px",
                    backgroundColor: "#2563eb",
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                    fontSize: "28px",
                    fontWeight: "bold",
                    color: "white",
                  }}
                >
                  A
                </div>
                <div
                  style={{
                    fontSize: "24px",
                    fontWeight: "700",
                    color: "#1e293b",
                  }}
                >
                  Avasara
                </div>
              </div>
              <div
                style={{
                  fontSize: "18px",
                  color: "#64748b",
                  textTransform: "capitalize",
                  fontWeight: "600",
                }}
              >
                {opportunity.opportunity_type}
              </div>
            </div>

            {/* Content */}
            <div
              style={{
                display: "flex",
                flexDirection: "column",
                gap: "32px",
                flex: 1,
                justifyContent: "center",
              }}
            >
              {/* Title */}
              <div
                style={{
                  fontSize: "56px",
                  fontWeight: "800",
                  lineHeight: "1.2",
                  color: "#0f172a",
                  letterSpacing: "-0.02em",
                }}
              >
                {title}
              </div>

              {/* Description */}
              <div
                style={{
                  fontSize: "28px",
                  lineHeight: "1.5",
                  color: "#475569",
                  maxWidth: "900px",
                }}
              >
                {description}
              </div>

              {/* Metadata Row */}
              <div
                style={{
                  display: "flex",
                  flexDirection: "row",
                  gap: "40px",
                  alignItems: "center",
                  marginTop: "16px",
                }}
              >
                {/* Reward */}
                {opportunity.reward_amount && (
                  <div
                    style={{
                      display: "flex",
                      flexDirection: "row",
                      alignItems: "center",
                      gap: "12px",
                    }}
                  >
                    <div
                      style={{
                        fontSize: "24px",
                        fontWeight: "700",
                        color: "#059669",
                      }}
                    >
                      💰 {rewardText}
                    </div>
                  </div>
                )}

                {/* Deadline */}
                <div
                  style={{
                    display: "flex",
                    flexDirection: "row",
                    alignItems: "center",
                    gap: "12px",
                  }}
                >
                  <div
                    style={{
                      fontSize: "24px",
                      fontWeight: "600",
                      color: "#dc2626",
                    }}
                  >
                    📅 {deadlineText}
                  </div>
                </div>

                {/* Location */}
                {opportunity.location && (
                  <div
                    style={{
                      display: "flex",
                      flexDirection: "row",
                      alignItems: "center",
                      gap: "12px",
                    }}
                  >
                    <div
                      style={{
                        fontSize: "24px",
                        fontWeight: "600",
                        color: "#64748b",
                      }}
                    >
                      📍 {opportunity.location}
                    </div>
                  </div>
                )}
              </div>

              {/* Skills Tags */}
              {opportunity.key_skills && opportunity.key_skills.length > 0 && (
                <div
                  style={{
                    display: "flex",
                    flexDirection: "row",
                    gap: "12px",
                    flexWrap: "wrap",
                    marginTop: "8px",
                  }}
                >
                  {opportunity.key_skills.slice(0, 5).map((skill: string, idx: number) => (
                    <div
                      key={idx}
                      style={{
                        padding: "8px 16px",
                        borderRadius: "8px",
                        backgroundColor: "#e0e7ff",
                        color: "#4338ca",
                        fontSize: "20px",
                        fontWeight: "600",
                      }}
                    >
                      {skill}
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Footer */}
            <div
              style={{
                display: "flex",
                flexDirection: "row",
                alignItems: "center",
                justifyContent: "space-between",
                width: "100%",
                paddingTop: "32px",
                borderTop: "2px solid #e2e8f0",
              }}
            >
              <div
                style={{
                  fontSize: "20px",
                  color: "#64748b",
                  fontWeight: "500",
                }}
              >
                {opportunity.company_name || opportunity.platform_name}
              </div>
              <div
                style={{
                  fontSize: "20px",
                  color: "#2563eb",
                  fontWeight: "700",
                }}
              >
                View Opportunity →
              </div>
            </div>
          </div>
        </div>
      ),
      {
        width: 1200,
        height: 630,
      }
    );
  } catch (error) {
    console.error("Error generating OG image:", error);
    return new Response("Failed to generate image", { status: 500 });
  }
}

