import { ImageResponse } from "next/og";
import { NextRequest } from "next/server";
import basicInfo from "@/data/basic.json";

export const runtime = "edge";

export async function GET(request: NextRequest) {
  try {
    const url = new URL(request.url);

    // Get parameters from URL
    const title = url.searchParams.get('title') || '';
    const rewardText = url.searchParams.get('reward') || '';
    const deadlineText = url.searchParams.get('deadline') || '';
    const opportunityType = url.searchParams.get('type') || '';
    const companyName = url.searchParams.get('company') || '';
    const location = url.searchParams.get('location') || '';

    const baseUrl = process.env.NEXT_PUBLIC_APP_URL || "https://useavasara.com";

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
                {/* Using PNG logo for OG image as SVGs are not supported in Satori <img> tags */}
                <img src={`${baseUrl}/assets/logo.png`} alt={basicInfo.name} width={64} height={64} />
              </div>
              <div
                style={{
                  fontSize: "18px",
                  color: "#64748b",
                  textTransform: "capitalize",
                  fontWeight: "600",
                }}
              >
                {opportunityType}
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
                {rewardText && (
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
                        display: "flex",
                        fontSize: "24px",
                        fontWeight: "700",
                        color: "#059669",
                      }}
                    >
                      {`💰 ${rewardText}`}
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
                      display: "flex",
                      fontSize: "24px",
                      fontWeight: "600",
                      color: "#dc2626",
                    }}
                  >
                    {`📅 ${deadlineText}`}
                  </div>
                </div>

                {/* Location */}
                {location && (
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
                        display: "flex",
                        fontSize: "24px",
                        fontWeight: "600",
                        color: "#64748b",
                        textTransform: "capitalize",
                      }}
                    >
                      {`📍 ${location}`}
                    </div>
                  </div>
                )}
              </div>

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
              {companyName && (
                <div
                  style={{
                    fontSize: "20px",
                    color: "#64748b",
                    fontWeight: "500",
                  }}
                >
                  {companyName}
                </div>
              )}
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
        headers: {
          "Cache-Control": "public, max-age=31536000, immutable",
        },
      }
    );
  } catch (error) {
    console.error("Error generating OG image:", error);
    return new Response("Failed to generate image", { status: 500 });
  }
}

