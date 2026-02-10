import { Metadata } from "next";
import { constructMetaData } from "@/utils/create-metadata";
import basicInfo from "@/data/basic.json";
import OpportunityClient from "./client";
import StatusSection from "@/components/sections/status";
import { ISingleOpportunity } from "@/types/opportunities";
import { Suspense } from "react";


async function getOpportunity(slug: string): Promise<{ opportunity: ISingleOpportunity | null; error: string | null }> {
    try {
        const apiUrl = process.env.NEXT_PUBLIC_API_BASE_URL;
        if (!apiUrl) {
            throw new Error("API_BASE_URL not configured");
        }

        const response = await fetch(`${apiUrl}/opportunities/${slug}`, {
            headers: {
                "Content-Type": "application/json",
            },
            next: { revalidate: 300 }, // Revalidate every 5 minutes
        });

        if (!response.ok) {
            const errorText = await response.text();
            let errorMessage = "Opportunity not found";
            try {
                const errorData = JSON.parse(errorText);
                errorMessage = errorData.detail || errorMessage;
            } catch {
                // If response is not JSON, use default message
            }
            return { opportunity: null, error: errorMessage };
        }

        const data = await response.json();
        return { opportunity: data.data || null, error: null };
    } catch (error) {
        console.error("Error fetching opportunity:", error);
        return { opportunity: null, error: error instanceof Error ? error.message : "Failed to fetch opportunity" };
    }
}

export async function generateMetadata({
    params,
}: {
    params: Promise<{ slug: string }>;
}): Promise<Metadata> {
    const { slug } = await params;
    const { opportunity } = await getOpportunity(slug);

    if (!opportunity) {
        return constructMetaData({
            title: "Opportunity Not Found",
            description: "The opportunity you're looking for doesn't exist.",
        });
    }

    // Format reward for display
    const rewardText = opportunity.reward_amount
        ? `${opportunity.currency?.toUpperCase() || "USD"} ${opportunity.reward_amount.toLocaleString()}`
        : "";

    // Format deadline
    const deadline = new Date(opportunity.deadline);
    const deadlineText = deadline.toLocaleDateString("en-US", {
        month: "long",
        day: "numeric",
        year: "numeric",
    });

    // Create SEO-optimized title (optimize for 50-60 chars, brand at end)
    // Google shows ~60 chars, but we want the key info first
    const titleMaxLength = 60;
    const brandSuffix = ` | ${basicInfo.name}`;
    const titlePrefix = opportunity.title.length + brandSuffix.length > titleMaxLength
        ? opportunity.title.substring(0, titleMaxLength - brandSuffix.length - 3) + "..."
        : opportunity.title;
    const title = `${titlePrefix}${brandSuffix}`;

    // Create rich description with key details
    const descriptionParts = [
        opportunity.description,
        opportunity.company_name && `by ${opportunity.company_name}`,
        rewardText && `Reward: ${rewardText}`,
        `Deadline: ${deadlineText}`,
        opportunity.location && `Location: ${opportunity.location}`,
    ].filter(Boolean);

    const description = descriptionParts.join(" • ");
    const finalDescription = description.length > 160 
        ? description.substring(0, 157).split(" ").slice(0, -1).join(" ") + "..."
        : description;

    // Build canonical URL
    const canonicalUrl = `${basicInfo.website}/opportunities/${slug}`;

    // Construct OG image URL with parameters
    const ogParams = new URLSearchParams({
        title: opportunity.title.length > 60 ? opportunity.title.substring(0, 57) + "..." : opportunity.title,
        reward: rewardText,
        deadline: deadlineText,
        type: opportunity.opportunity_type,
        company: opportunity.company_name || '',
        location: opportunity.location || ''
    });

    const ogImageUrl = `${basicInfo.website}/api/og/opportunity/image?${ogParams.toString()}`;

    // Keywords from skills
    const keywords = [
        opportunity.opportunity_type,
        ...(opportunity.key_skills || []),
        opportunity.platform_name,
        opportunity.company_name,
        "opportunity",
        "job",
        "grant",
        "scholarship",
        "hackathon",
        "freelance",
    ]
        .filter(Boolean)
        .join(", ");

    return constructMetaData({
        title,
        description: finalDescription,
        ogImage: ogImageUrl,
        url: canonicalUrl,
        keywords,
        type: "article",
    });
}

export default async function OpportunityPage({
    params,
    searchParams,
}: {
    params: Promise<{ slug: string }>;
    searchParams: Promise<{ telegram_username?: string }>;
}) {
    const { slug } = await params;
    const resolvedSearchParams = await searchParams;
    const { opportunity, error } = await getOpportunity(slug);

    if (!opportunity) {
        return (
            <StatusSection title="Opportunity Not Found" success={false}>
                <p>{error || "The opportunity you're looking for doesn't exist."}</p>
                <p className="mt-2 text-xs">
                    <a href="/" className="text-blue-500 hover:underline">
                        Return to home
                    </a>
                </p>
            </StatusSection>
        );
    }

    // Format deadline
    const deadline = new Date(opportunity.deadline);
    const deadlineText = deadline.toLocaleDateString("en-US", {
        month: "long",
        day: "numeric",
        year: "numeric",
    });

  // Breadcrumb Structured Data (JSON-LD) for SEO
  const breadcrumbData = {
    "@context": "https://schema.org",
    "@type": "BreadcrumbList",
    itemListElement: [
      {
        "@type": "ListItem",
        position: 1,
        name: "Home",
        item: basicInfo.website,
      },
      {
        "@type": "ListItem",
        position: 2,
        name: "Opportunities",
        item: `${basicInfo.website}/opportunities`,
      },
      {
        "@type": "ListItem",
        position: 3,
        name: opportunity.title,
        item: `${basicInfo.website}/opportunities/${slug}`,
      },
    ],
  };

  // Structured Data (JSON-LD) for SEO
  const isJob = opportunity.opportunity_type === "job";
  const isGrant = opportunity.opportunity_type === "grant" || opportunity.opportunity_type === "scholarship";
  const isEvent = opportunity.opportunity_type === "events" || opportunity.opportunity_type === "hackathon";

  const structuredData = {
    "@context": "https://schema.org",
    "@type": isJob ? "JobPosting" : isGrant ? "Grant" : isEvent ? "Event" : "Event",
    name: opportunity.title,
    title: opportunity.title,
    description: opportunity.description,
    datePosted: opportunity.created_at,
    dateModified: opportunity.updated_at,
    validThrough: opportunity.deadline,
    ...(isJob && {
      employmentType: "FULL_TIME",
      hiringOrganization: {
        "@type": "Organization",
        name: opportunity.company_name || basicInfo.name,
        sameAs: basicInfo.website,
      },
      jobLocation: {
        "@type": "Place",
        address: {
          "@type": "PostalAddress",
          addressLocality: opportunity.location || "Remote",
          addressRegion: "Global",
          addressCountry: "US",
        },
      },
    }),
    ...(isEvent && {
      startDate: opportunity.created_at, // Fallback to created_at if no start date
      endDate: opportunity.deadline,
      eventStatus: "https://schema.org/EventScheduled",
      eventAttendanceMode: opportunity.location?.toLowerCase().includes("remote") || !opportunity.location
        ? "https://schema.org/OnlineEventAttendanceMode"
        : "https://schema.org/OfflineEventAttendanceMode",
      location: opportunity.location?.toLowerCase().includes("remote") || !opportunity.location
        ? {
            "@type": "VirtualLocation",
            url: `${basicInfo.website}/opportunities/${slug}`,
          }
        : {
            "@type": "Place",
            name: opportunity.location,
            address: {
              "@type": "PostalAddress",
              addressLocality: opportunity.location,
            },
          },
      organizer: {
        "@type": "Organization",
        name: opportunity.company_name || basicInfo.name,
        url: basicInfo.website,
      },
      image: `${basicInfo.website}/api/og/opportunity/image?title=${encodeURIComponent(opportunity.title)}`,
    }),
    ...((!isJob && !isEvent && opportunity.company_name) && {
      hiringOrganization: {
        "@type": "Organization",
        name: opportunity.company_name,
      },
    }),
    ...((!isJob && !isEvent && opportunity.location) && {
      jobLocation: {
        "@type": "Place",
        address: {
          "@type": "PostalAddress",
          addressLocality: opportunity.location,
        },
      },
    }),
    ...(opportunity.reward_amount && {
      baseSalary: {
        "@type": "MonetaryAmount",
        currency: opportunity.currency || "USD",
        value: {
          "@type": "QuantitativeValue",
          value: opportunity.reward_amount,
        },
      },
    }),
    ...(opportunity.key_skills && opportunity.key_skills.length > 0 && {
      skills: opportunity.key_skills.join(", "),
    }),
    url: `${basicInfo.website}/opportunities/${slug}`,
    mainEntityOfPage: {
      "@type": "WebPage",
      "@id": `${basicInfo.website}/opportunities/${slug}`,
    },
  };

  return (
    <>
      {/* Breadcrumb Structured Data for SEO */}
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(breadcrumbData) }}
      />
      
      {/* Opportunity Structured Data for SEO */}
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(structuredData) }}
      />

            {/* Visible SEO-friendly content - NOT hidden (Google penalizes hidden content) */}
            <div className="sr-only">
                <p>{opportunity.description}</p>
                {opportunity.company_name && <p>Company: {opportunity.company_name}</p>}
                <p>Platform: {opportunity.platform_name}</p>
                <p>Type: {opportunity.opportunity_type}</p>
                <p>Deadline: {deadlineText}</p>
                {opportunity.location && <p>Location: {opportunity.location}</p>}
                {opportunity.reward_amount && (
                    <p>
                        Reward: {opportunity.currency?.toUpperCase() || "USD"} {opportunity.reward_amount.toLocaleString()}
                    </p>
                )}
                {opportunity.key_skills && opportunity.key_skills.length > 0 && (
                    <p>Skills: {opportunity.key_skills.join(", ")}</p>
                )}
            </div>

            {/* Client component handles redirect */}
            <Suspense fallback={
                <StatusSection title="Loading opportunity..." success={true}>
                    <p>Please wait while we load the details.</p>
                </StatusSection>
            }>
                <OpportunityClient
                    slug={slug}
                    opportunity={opportunity}
                    telegramUsername={resolvedSearchParams.telegram_username}
                />
            </Suspense>
        </>
    );
}
