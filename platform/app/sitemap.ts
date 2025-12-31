import { MetadataRoute } from "next";
import basicInfo from "@/data/basic.json";

interface Opportunity {
  id: number;
  slug: string | null;
  updated_at: string;
}

async function getAllOpportunities(): Promise<Opportunity[]> {
  try {
    const apiUrl = process.env.NEXT_PUBLIC_API_BASE_URL;
    if (!apiUrl) {
      console.warn("API_BASE_URL not configured, skipping opportunities in sitemap");
      return [];
    }

    // Fetch all active opportunities (we'll paginate through them)
    const opportunities: Opportunity[] = [];
    let page = 1;
    const pageSize = 100; // Fetch 100 at a time
    let hasMore = true;

    while (hasMore) {
      try {
        const response = await fetch(
          `${apiUrl}/opportunities?page=${page}&size=${pageSize}&expired=false`,
          {
            headers: {
              "Content-Type": "application/json",
            },
            next: { revalidate: 3600 }, // Revalidate every hour
          }
        );

        if (!response.ok) {
          break;
        }

        const data = await response.json();
        if (data.success && data.data?.data) {
          const pageOpportunities = data.data.data
            .filter((opp: any) => opp.slug || opp.id) // Only include opportunities with slug or id
            .map((opp: any) => ({
              id: opp.id,
              slug: opp.slug || opp.id.toString(), // Fallback to ID if no slug
              updated_at: opp.updated_at,
            }));

          opportunities.push(...pageOpportunities);

          // Check if there are more pages
          const totalPages = data.data.total_pages || 0;
          hasMore = page < totalPages;
          page++;
        } else {
          hasMore = false;
        }
      } catch (error) {
        console.error(`Error fetching opportunities page ${page}:`, error);
        hasMore = false;
      }
    }

    return opportunities;
  } catch (error) {
    console.error("Error fetching opportunities for sitemap:", error);
    return [];
  }
}

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const baseUrl = basicInfo.website;
  const now = new Date();

  // Static pages
  const staticPages: MetadataRoute.Sitemap = [
    {
      url: baseUrl,
      lastModified: now,
      changeFrequency: "daily",
      priority: 1.0,
    },
    {
      url: `${baseUrl}/auth`,
      lastModified: now,
      changeFrequency: "monthly",
      priority: 0.8,
    },
    {
      url: `${baseUrl}/dashboard`,
      lastModified: now,
      changeFrequency: "daily",
      priority: 0.9,
    },
    {
      url: `${baseUrl}/dashboard/bounties`,
      lastModified: now,
      changeFrequency: "daily",
      priority: 0.8,
    },
    {
      url: `${baseUrl}/dashboard/projects`,
      lastModified: now,
      changeFrequency: "daily",
      priority: 0.8,
    },
    {
      url: `${baseUrl}/dashboard/grants`,
      lastModified: now,
      changeFrequency: "daily",
      priority: 0.8,
    },
    {
      url: `${baseUrl}/dashboard/events`,
      lastModified: now,
      changeFrequency: "daily",
      priority: 0.8,
    },
    {
      url: `${baseUrl}/privacy-policy`,
      lastModified: now,
      changeFrequency: "yearly",
      priority: 0.5,
    },
    {
      url: `${baseUrl}/terms-and-conditions`,
      lastModified: now,
      changeFrequency: "yearly",
      priority: 0.5,
    },
  ];

  // Fetch all opportunities
  const opportunities = await getAllOpportunities();

  // Generate opportunity pages
  const opportunityPages: MetadataRoute.Sitemap = opportunities.map((opp) => ({
    url: `${baseUrl}/opportunities/${opp.slug}`,
    lastModified: new Date(opp.updated_at),
    changeFrequency: "weekly" as const,
    priority: 0.7,
  }));

  // Combine all pages
  return [...staticPages, ...opportunityPages];
}

