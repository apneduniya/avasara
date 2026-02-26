import { Metadata, Viewport } from "next";
import { WithContext, JobPosting, Event, Grant, WebPage, Organization } from "schema-dts";
import { constructMetaData, constructViewport } from "@/utils/create-metadata";
import basicInfo from "@/data/basic.json";
import OpportunityClient from "./client";
import StatusSection from "@/components/sections/status";
import { ISingleOpportunity } from "@/types/opportunities";
import { Suspense } from "react";
import { auth } from "@/lib/auth";
import { headers as getNextHeaders } from "next/headers";


async function getOpportunity(slug: string): Promise<{ opportunity: ISingleOpportunity | null; error: string | null; isAuthenticated: boolean }> {
  try {
    const apiUrl = process.env.NEXT_PUBLIC_API_BASE_URL;
    if (!apiUrl) {
      throw new Error("API_BASE_URL not configured");
    }

    // Official better-auth way to get session in Server Components
    const headersList = await getNextHeaders();
    const session = await auth.api.getSession({
      headers: headersList,
    });

    const fetchHeaders: Record<string, string> = {
      "Content-Type": "application/json",
    };

    // If session exists, pass the token
    if (session?.session?.token) {
      fetchHeaders["Authorization"] = `Bearer ${session.session.token}`;
    }

    const response = await fetch(`${apiUrl}/opportunities/${slug}`, {
      headers: fetchHeaders,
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
      return { opportunity: null, error: errorMessage, isAuthenticated: !!session };
    }

    const data = await response.json();
    return { opportunity: data.data || null, error: null, isAuthenticated: !!session };
  } catch (error) {
    console.error("Error fetching opportunity:", error);
    return { opportunity: null, error: error instanceof Error ? error.message : "Failed to fetch opportunity", isAuthenticated: false };
  }
}

export async function generateViewport(): Promise<Viewport> {
  return constructViewport("#3b82f6");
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
  const deadline = new Date(opportunity.deadline || "");
  const deadlineText = deadline.toLocaleDateString("en-US", {
    month: "long",
    day: "numeric",
    year: "numeric",
  });

  // CTR-optimized titles: type-specific, no emoji, front-load value
  const titleMaxLength = 60;
  const brandSuffix = ` | ${basicInfo.name}`;
  const company = opportunity.company_name || "";
  const isRemote = !opportunity.location || opportunity.location.toLowerCase().includes("remote");

  let actionTitle: string;
  const type = opportunity.opportunity_type;
  if (["job", "internship", "freelance"].includes(type)) {
    actionTitle = company
      ? `${opportunity.title} at ${company}`
      : opportunity.title;
    if (rewardText) actionTitle += ` — ${rewardText}`;
    else if (isRemote) actionTitle += " — Remote";
  } else if (["grant", "scholarship", "fellowship"].includes(type)) {
    actionTitle = rewardText ? `${opportunity.title} — Up to ${rewardText}` : opportunity.title;
  } else if (["hackathon", "events"].includes(type)) {
    actionTitle = opportunity.deadline
      ? `${opportunity.title} — Deadline ${deadlineText}`
      : opportunity.title;
    if (rewardText) actionTitle += ` • ${rewardText}`;
  } else {
    actionTitle = rewardText ? `${opportunity.title} — ${rewardText}` : opportunity.title;
  }

  const titlePrefix = actionTitle.length + brandSuffix.length > titleMaxLength
    ? actionTitle.substring(0, titleMaxLength - brandSuffix.length - 3) + "..."
    : actionTitle;
  const title = `${titlePrefix}${brandSuffix}`;

  // Create rich description with key details + CTA
  const details = opportunity.details;
  let detailSnippet = "";
  
  if (details) {
    if ("responsibilities" in details && details.responsibilities?.length > 0) {
      detailSnippet = `Responsibilities: ${details.responsibilities.slice(0, 2).join(", ")}. `;
    } else if ("requirements" in details && details.requirements?.length > 0) {
      detailSnippet = `Requirements: ${details.requirements.slice(0, 2).join(", ")}. `;
    } else if ("themes" in details && details.themes?.length > 0) {
      detailSnippet = `Themes: ${details.themes.slice(0, 3).join(", ")}. `;
    }
  }

  const urgencySnippet = opportunity.deadline 
    ? `Apply before ${deadlineText}! `
    : "";

  const descriptionParts = [
    opportunity.is_featured ? "Featured: " : "",
    urgencySnippet,
    detailSnippet,
    opportunity.description,
    opportunity.company_name && `by ${opportunity.company_name}`,
    rewardText && `Reward: ${rewardText}`,
    opportunity.location && `Location: ${opportunity.location}`,
  ].filter(Boolean);

  let description = descriptionParts.join(" • ");
  // Add CTA for CTR
  if (!description.toLowerCase().includes("apply") && !description.toLowerCase().includes("view")) {
    description += " — Apply now on Avasara.";
  }
  const finalDescription = description.length > 160
    ? description.substring(0, 157).split(" ").slice(0, -1).join(" ") + "..."
    : description;

  // Build canonical URL
  const canonicalUrl = `${basicInfo.website}/opportunities/${slug}`;

  // Construct OG image URL with parameters
  const ogParams = new URLSearchParams({
    title: opportunity.title.length > 60 ? opportunity.title.substring(0, 57) + "..." : opportunity.title,
    type: opportunity.opportunity_type,
    company: opportunity.company_name || '',
    reward: opportunity.formatted_reward_amount || '',
    logo: opportunity.company_logo || ''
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
    label1: "Reward",
    data1: opportunity.formatted_reward_amount || "Not Specified",
    label2: "Deadline",
    data2: deadlineText,
    publishedTime: opportunity.created_at || "",
    section: opportunity.opportunity_type,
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
  const { opportunity, error, isAuthenticated } = await getOpportunity(slug);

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
  const deadline = new Date(opportunity.deadline || "");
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

  // Structured Data (JSON-LD) for SEO using schema-dts
  const isJob = ["job", "internship", "freelance"].includes(opportunity.opportunity_type);
  const isEvent = ["events", "hackathon"].includes(opportunity.opportunity_type);
  // Fellowships and Grants often fit better as FinancialProduct or similar, but WebPage is safest if they don't fit Job/Event perfectly.
  // However, specifically for generic "Grant" or "Scholarship", schema.org has "Grant".
  const isGrant = ["grant", "scholarship", "fellowship"].includes(opportunity.opportunity_type);

  let structuredData: WithContext<JobPosting | Event | Grant | WebPage>;

  const baseSchema = {
    "@context": "https://schema.org",
    name: opportunity.title,
    description: opportunity.description,
    image: `${basicInfo.website}/api/og/opportunity/image?title=${encodeURIComponent(opportunity.title)}`,
    url: `${basicInfo.website}/opportunities/${slug}`,
    mainEntityOfPage: {
      "@type": "WebPage",
      "@id": `${basicInfo.website}/opportunities/${slug}`,
    },
  } as const;

  const organization: Organization = {
    "@type": "Organization",
    name: opportunity.company_name || basicInfo.name,
    url: basicInfo.website,
    logo: `${basicInfo.website}${basicInfo.logo}`,
  };

  if (isJob) {
    const jobPosted = opportunity.created_at;
    const employmentTypeMap: Record<string, "FULL_TIME" | "PART_TIME" | "CONTRACTOR" | "TEMPORARY" | "INTERN"> = {
      "job": "FULL_TIME",
      "internship": "INTERN",
      "freelance": "CONTRACTOR",
    };

    const jobSchema: WithContext<JobPosting> = {
      ...baseSchema,
      "@context": "https://schema.org",
      "@type": "JobPosting",
      title: opportunity.title,
      datePosted: jobPosted || "",
      ...(opportunity.updated_at && { dateModified: opportunity.updated_at }),
      validThrough: opportunity.deadline || "",
      employmentType: employmentTypeMap[opportunity.opportunity_type] || "FULL_TIME",
      hiringOrganization: organization,
      baseSalary: opportunity.reward_amount ? {
        "@type": "MonetaryAmount",
        currency: opportunity.currency || "USD",
        value: {
          "@type": "QuantitativeValue",
          value: opportunity.reward_amount,
          unitText: "YEAR" // Assumption, can be refined if data supports it
        }
      } : undefined,
      experienceRequirements: (opportunity.details as any)?.experience_level,
      responsibilities: (opportunity.details as any)?.responsibilities?.join(", "),
      skills: (opportunity.details as any)?.requirements?.join(", ") || opportunity.key_skills?.join(", "),
    };

    // Location Handling for Jobs
    if (opportunity.location?.toLowerCase().includes("remote") || !opportunity.location) {
      jobSchema.jobLocationType = "TELECOMMUTE";
      jobSchema.applicantLocationRequirements = {
        "@type": "Country",
        name: "Worldwide" // Note: Google prefers ISO codes but "Worldwide" is common fallback if strict code unknown.
        // For strict compliance, this should be specific countries.
      };
    } else {
      jobSchema.jobLocation = {
        "@type": "Place",
        address: {
          "@type": "PostalAddress",
          addressLocality: opportunity.location,
          // addressCountry: "US" // Removed hardcoded US based on user feedback
        }
      };
    }
    structuredData = jobSchema;

  } else if (isEvent) {
    // For events, use deadline as both start and end date if no explicit start date exists
    // This is a common pattern for opportunities/events where registration deadline = event date
    const eventStartDate = opportunity.created_at; // Could be improved with explicit startDate field
    const eventEndDate = opportunity.deadline;

    // Ensure location is always present and properly structured
    const isRemoteEvent = !opportunity.location || opportunity.location.toLowerCase().includes("remote") || opportunity.location.toLowerCase().includes("online");

    const eventLocation: any = isRemoteEvent
      ? {
        "@type": "VirtualLocation" as const,
        url: `${basicInfo.website}/opportunities/${slug}`,
        name: "Online Event"
      }
      : {
        "@type": "Place" as const,
        name: opportunity.location,
        address: {
          "@type": "PostalAddress" as const,
          addressLocality: opportunity.location,
          addressCountry: "US" // Default to US, can be made configurable
        }
      };

    structuredData = {
      ...baseSchema,
      "@context": "https://schema.org",
      "@type": "Event",
      name: opportunity.title,
      description: (opportunity.details as any)?.agenda_highlights?.length > 0 
        ? `${opportunity.description} Highlights: ${(opportunity.details as any).agenda_highlights.join(", ")}`
        : opportunity.description,
      startDate: eventStartDate || "",
      endDate: eventEndDate || "",
      eventStatus: "https://schema.org/EventScheduled",
      eventAttendanceMode: isRemoteEvent
        ? "https://schema.org/OnlineEventAttendanceMode"
        : "https://schema.org/OfflineEventAttendanceMode",
      location: eventLocation,
      organizer: organization,
      // For hackathons/events, performer represents participants/teams, not the organizer
      performer: opportunity.opportunity_type === "hackathon"
        ? {
          "@type": "Organization",
          name: (opportunity.details as any)?.themes?.length > 0 
            ? `Themes: ${(opportunity.details as any).themes.join(", ")}`
            : "Event Participants"
        }
        : organization, // For other events, organizer might also be performer
      // Offers should represent registration/ticket pricing, not necessarily the reward
      offers: opportunity.reward_amount && opportunity.reward_amount > 0
        ? {
          "@type": "Offer",
          url: `${basicInfo.website}/opportunities/${slug}`,
          price: opportunity.reward_amount.toString(),
          priceCurrency: opportunity.currency || "USD",
          availability: "https://schema.org/InStock",
          validFrom: opportunity.created_at || "",
          description: opportunity.opportunity_type === "hackathon" ? "Registration Fee" : "Event Fee"
        }
        : {
          "@type": "Offer",
          url: `${basicInfo.website}/opportunities/${slug}`,
          price: "0",
          priceCurrency: "USD",
          availability: "https://schema.org/InStock",
          validFrom: opportunity.created_at || "",
          description: "Free Event"
        },
      // Add image for better rich results
      image: opportunity.company_logo
        ? `${opportunity.company_logo}`
        : `${basicInfo.website}/api/og/opportunity/image?title=${encodeURIComponent(opportunity.title)}`
    };
  } else if (isGrant) {
    // Schema.org has a "Grant" type, often under FinancialProduct or Intangible
    structuredData = {
      ...baseSchema,
      "@context": "https://schema.org",
      "@type": "Grant",
      name: opportunity.title,
      sponsor: organization,
    };
  } else {
    // Fallback for generic WebPage
    structuredData = {
      ...baseSchema,
      "@context": "https://schema.org",
      "@type": "WebPage",
    };
  }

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
          isAuthenticated={isAuthenticated}
        />
      </Suspense>
    </>
  );
}
