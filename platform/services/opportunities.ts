import { ApiResponse } from "@/types/api";
import { buildApiResponse } from "@/utils/build-api-response";
import platformLogoData from "@/data/platform-logo.json";
import { callBackendApi } from "@/utils/backend-api";
import { BackendApiEndpoint } from "@/data/backend-api-endpoints";
import { IOpportunity, OpportunitiesForYouParams, OpportunitiesParams } from "@/types/opportunities";
import { PageResponse } from "@/types/common";

export type MockOpportunity = {
  id: number;
  platform: keyof typeof platformLogoData;
  title: string;
  description: string;
  created_at: Date;
};

export class OpportunitiesService {
  async getRealtimeOpportunities(): Promise<ApiResponse<MockOpportunity[]>> {
    const staticData: MockOpportunity[] = [
      {
        id: 1,
        platform: "luma",
        title: "BNB Chain x YZi Labs Hack Series: Bengaluru",
        description:
          "Participate in the BNB Chain x YZi Labs Hack Series in Bengaluru.",
        created_at: new Date(),
      },
      {
        id: 2,
        platform: "superteam",
        title: "Memelord",
        description:
          "Roaster is hiring a part-time Memelord to create viral memes.",
        created_at: new Date(),
      },
      {
        id: 3,
        platform: "karmahq",
        title: "Fluence Cloudless Compute Grants",
        description:
          "Grants for TON ecosystem projects needing high-performance compute.",
        created_at: new Date(),
      },
      {
        id: 4,
        platform: "luma",
        title: "HeLa PORT Day ✦ Gujarat, INDIA ✦",
        description: "Offline blockchain and AI event hosted by HeLa Labs.",
        created_at: new Date(),
      },
      {
        id: 5,
        platform: "luma",
        title: "Cursor Riyadh Workshop",
        description: "Workshop focused on data science and AI.",
        created_at: new Date(),
      },
      {
        id: 6,
        platform: "superteam",
        title: "Proof of Skill Challenge: New Business Professionals",
        description: "Create a business review of a Solana ecosystem vertical.",
        created_at: new Date(),
      },
      {
        id: 7,
        platform: "karmahq",
        title: "Web3 For Universities",
        description: "Grant supporting web3 education in African universities.",
        created_at: new Date(),
      },
      {
        id: 8,
        platform: "luma",
        title: "🧠 2026 AI Predictions: The Over/Under 📈",
        description: "A deep dive into AI predictions for 2026.",
        created_at: new Date(),
      },
      {
        id: 9,
        platform: "superteam",
        title: "Scrolly x Superteam UK | No-Code Game Jam",
        description: "Month-long no-code game jam with a prize pool.",
        created_at: new Date(),
      },
      {
        id: 10,
        platform: "luma",
        title: "Café Cursor Almaty",
        description: "Cursor Community meetup in Almaty.",
        created_at: new Date(),
      },

      {
        id: 11,
        platform: "superteam",
        title: "Defx UGC Video Bounty",
        description: "Create videos explaining Tokenised Vaults.",
        created_at: new Date(),
      },
      {
        id: 12,
        platform: "superteam",
        title: "Fere AI UGC Bounty",
        description: "Showcase real crypto workflows using Fere AI.",
        created_at: new Date(),
      },
      {
        id: 13,
        platform: "superteam",
        title: "DERP XMAS CHALLENGE",
        description: "Write a post about derp.trade and engage the community.",
        created_at: new Date(),
      },
      {
        id: 14,
        platform: "superteam",
        title: "Superteam Poland 2025 Highlights Contest",
        description: "Share highlights from Superteam Poland events.",
        created_at: new Date(),
      },
      {
        id: 15,
        platform: "superteam",
        title: "Proof of Skill: New Web3 Developers",
        description: "Complete the Anchor Vault challenge and share learnings.",
        created_at: new Date(),
      },
      {
        id: 16,
        platform: "superteam",
        title: "Proof of Skill: Business Internship",
        description: "Short project for a Solana ecosystem startup.",
        created_at: new Date(),
      },
      {
        id: 17,
        platform: "superteam",
        title: "Proof of Skill: Creator Internship",
        description: "Creator internship in the Solana UK ecosystem.",
        created_at: new Date(),
      },
      {
        id: 18,
        platform: "superteam",
        title: "Proof of Skill: Mid-Skill Developers",
        description: "Assembly Memo challenge for experienced devs.",
        created_at: new Date(),
      },
      {
        id: 19,
        platform: "superteam",
        title: "Proof of Skill: New Creators",
        description: "Create content covering Solana ecosystem news.",
        created_at: new Date(),
      },
      {
        id: 20,
        platform: "superteam",
        title: "AIxBlock Bug Bounty Program",
        description: "Identify and report vulnerabilities in AIxBlock.",
        created_at: new Date(),
      },

      {
        id: 21,
        platform: "karmahq",
        title: "Polygon Audit Support Program",
        description: "Funding for smart contract audits on Polygon.",
        created_at: new Date(),
      },
      {
        id: 22,
        platform: "karmahq",
        title: "Polygon Creator Amplification Program",
        description: "Support for creators producing Polygon content.",
        created_at: new Date(),
      },
      {
        id: 23,
        platform: "karmahq",
        title: "X1 Ecochain Grant",
        description: "Non-dilutive grants for teams building on X1.",
        created_at: new Date(),
      },
      {
        id: 24,
        platform: "karmahq",
        title: "Miden Pioneer Program",
        description: "Funding for early Miden ecosystem builders.",
        created_at: new Date(),
      },
      {
        id: 25,
        platform: "karmahq",
        title: "Endless Education Fund",
        description: "Developer grants for Endless Protocol dApps.",
        created_at: new Date(),
      },
      {
        id: 26,
        platform: "karmahq",
        title: "Wire Network Incubator",
        description: "12-week accelerator for DeFi, gaming, and AI.",
        created_at: new Date(),
      },
      {
        id: 27,
        platform: "karmahq",
        title: "Zcash Community Grants Program",
        description: "Funding for Zcash community initiatives.",
        created_at: new Date(),
      },
      {
        id: 28,
        platform: "karmahq",
        title: "Sia Grants",
        description: "Funding decentralized storage research.",
        created_at: new Date(),
      },
      {
        id: 29,
        platform: "karmahq",
        title: "COTI Builders Program",
        description: "Grants for privacy-focused dApps on COTI.",
        created_at: new Date(),
      },
      {
        id: 30,
        platform: "karmahq",
        title: "Agent Builder Incentive Programme",
        description: "Incentives for publishing agents on Warden.",
        created_at: new Date(),
      },

      {
        id: 31,
        platform: "karmahq",
        title: "Rayls Developer Grants Program",
        description: "Grants to onboard builders to Rayls Public Chain.",
        created_at: new Date(),
      },
      {
        id: 32,
        platform: "karmahq",
        title: "Polymarket Builders Program",
        description: "Funding for apps built on Polymarket.",
        created_at: new Date(),
      },
      {
        id: 33,
        platform: "karmahq",
        title: "Optimism ASP",
        description: "Audit Service Provider grants for Optimism.",
        created_at: new Date(),
      },
      {
        id: 34,
        platform: "karmahq",
        title: "Optimism Season 8 – Growth Grants",
        description: "Funding to boost TVL in Optimism superchain.",
        created_at: new Date(),
      },
      {
        id: 35,
        platform: "karmahq",
        title: "Optimism Season 8 – Audit Grants",
        description: "Grants to cover audit costs.",
        created_at: new Date(),
      },
      {
        id: 36,
        platform: "karmahq",
        title: "Ronin Forge Innovation Grant",
        description: "Support for Ronin game and app developers.",
        created_at: new Date(),
      },
      {
        id: 37,
        platform: "karmahq",
        title: "Autonomys Ecosystem Grants Program",
        description: "Grants for AI and infrastructure in Autonomys.",
        created_at: new Date(),
      },
      {
        id: 38,
        platform: "karmahq",
        title: "Lisk Builder Grant",
        description: "Funding for Lisk ecosystem builders.",
        created_at: new Date(),
      },
      {
        id: 39,
        platform: "luma",
        title: "Stop. Scroll.",
        description: "Offline web3 culture event.",
        created_at: new Date(),
      },
      {
        id: 40,
        platform: "luma",
        title: "Cursor Meetup Novi Sad",
        description: "Community meetup in Novi Sad.",
        created_at: new Date(),
      },

      {
        id: 41,
        platform: "luma",
        title: "Cursor Hackathon Bujumbura",
        description: "Hackathon for developers in Bujumbura.",
        created_at: new Date(),
      },
      {
        id: 42,
        platform: "luma",
        title: "Cursor Meetup Phoenix",
        description: "Tech meetup in Phoenix.",
        created_at: new Date(),
      },
      {
        id: 43,
        platform: "luma",
        title: "Cursor Community Meetup Cologne",
        description: "Community meetup in Cologne.",
        created_at: new Date(),
      },
      {
        id: 44,
        platform: "luma",
        title: "Collective Intelligence: THINK with Machines",
        description: "AI decision-making session with industry leaders.",
        created_at: new Date(),
      },
      {
        id: 45,
        platform: "luma",
        title: "Collective Intelligence: LEARN with Machines",
        description: "AI learning session with ex-BCG & KPMG leaders.",
        created_at: new Date(),
      },
      {
        id: 46,
        platform: "luma",
        title: "Ethical Frameworks Under Frontier AI Models",
        description: "Discussion on AI ethics and alignment.",
        created_at: new Date(),
      },
      {
        id: 47,
        platform: "luma",
        title: "AI x Mental Health Forum",
        description: "Exploring AI's role in mental health.",
        created_at: new Date(),
      },
      {
        id: 48,
        platform: "luma",
        title: "AI Collective Durham Meetup",
        description: "Local AI community meetup in Durham.",
        created_at: new Date(),
      },
      {
        id: 49,
        platform: "luma",
        title: "AI Collective Salt Lake City Meetup",
        description: "Brand visibility in AI search.",
        created_at: new Date(),
      },
      {
        id: 50,
        platform: "luma",
        title: "KingHacks 2026 Opens",
        description: "Hackathon for developers and tech enthusiasts.",
        created_at: new Date(),
      },

      {
        id: 51,
        platform: "karmahq",
        title: "BlobBuilder",
        description: "Ethereum BlobKit builder grants.",
        created_at: new Date(),
      },
      {
        id: 52,
        platform: "karmahq",
        title: "Livepeer Funding Phase 2",
        description: "Community treasury funding for Livepeer.",
        created_at: new Date(),
      },
      {
        id: 53,
        platform: "karmahq",
        title: "Livepeer Funding Phase 3",
        description: "Grants for Livepeer ecosystem growth.",
        created_at: new Date(),
      },
      {
        id: 54,
        platform: "karmahq",
        title: "Regen Rio de Janeiro #1",
        description: "Quadratic funding for nonprofits in Rio.",
        created_at: new Date(),
      },
      {
        id: 55,
        platform: "superteam",
        title: "Christmas Music Contest",
        description: "Create a Christmas-themed music track.",
        created_at: new Date(),
      },
      {
        id: 56,
        platform: "superteam",
        title: "Create Banger Content for CatLumpurr 2026",
        description: "Promote CatLumpurr event via social content.",
        created_at: new Date(),
      },
      {
        id: 57,
        platform: "superteam",
        title: "Yara Social Media Bounty",
        description: "Create social content showcasing Yara.",
        created_at: new Date(),
      },
      {
        id: 58,
        platform: "superteam",
        title: "Donut AI Fanart Contest",
        description: "Create fanart for Donut AI’s mascot.",
        created_at: new Date(),
      },
      {
        id: 59,
        platform: "superteam",
        title: "Build Analytics Platform for Xandeum",
        description: "Develop analytics platform for pNodes.",
        created_at: new Date(),
      },
      {
        id: 60,
        platform: "superteam",
        title: "Video Recap of Solana Ecosystem 2025",
        description: "Create a video recap of Solana in 2025.",
        created_at: new Date(),
      },

      {
        id: 61,
        platform: "superteam",
        title: "$250 AI Blog Writing Contest",
        description: "Write an AI-focused blog for PayRam.",
        created_at: new Date(),
      },
      {
        id: 62,
        platform: "karmahq",
        title: "Agent Builder Incentive Programme",
        description: "Publish agents and earn incentives.",
        created_at: new Date(),
      },
      {
        id: 63,
        platform: "karmahq",
        title: "Wire Network Incubator Program",
        description: "Accelerator for Web3 and AI startups.",
        created_at: new Date(),
      },
      {
        id: 64,
        platform: "karmahq",
        title: "X1 Ecochain AI Grants",
        description: "AI-focused grants on X1 Ecochain.",
        created_at: new Date(),
      },
      {
        id: 65,
        platform: "karmahq",
        title: "COTI Privacy Grants",
        description: "Support for privacy-preserving apps.",
        created_at: new Date(),
      },
      {
        id: 66,
        platform: "karmahq",
        title: "Zcash Developer Grants",
        description: "Funding for Zcash protocol development.",
        created_at: new Date(),
      },
      {
        id: 67,
        platform: "luma",
        title: "HeLa PORT Day ✦ Delhi, INDIA ✦",
        description: "Online blockchain and AI discussions.",
        created_at: new Date(),
      },
      {
        id: 68,
        platform: "luma",
        title: "HeLa PORT Day ✦ Maharashtra, INDIA ✦",
        description: "Offline HeLa Labs event in Maharashtra.",
        created_at: new Date(),
      },
      {
        id: 69,
        platform: "luma",
        title: "HeLa PORT Day ✦ Uttar Pradesh, INDIA ✦",
        description: "Blockchain and AI meetup in Uttar Pradesh.",
        created_at: new Date(),
      },
    ];

    // random data only the first 5
    const randomData: MockOpportunity[] = staticData
      .sort(() => Math.random() - 0.5)
      .slice(0, 5)
      .map((item) => ({
        id: item.id,
        platform: item.platform,
        title: item.title,
        description: item.description,
        created_at: item.created_at,
      }));

    return buildApiResponse({ success: true, data: randomData });
  }

  async forYou(
    params: OpportunitiesForYouParams,
    signal?: AbortSignal,
  ): Promise<ApiResponse<PageResponse<IOpportunity>>> {
    try {
      const response: ApiResponse<PageResponse<IOpportunity>> =
        await callBackendApi(
          {
            endpoint: BackendApiEndpoint.OPPORTUNITIES_FOR_YOU,
            method: "GET",
            params: {
              page: params.page?.toString() || "1",
              size: params.size?.toString() || "25",
              sort: params.sort?.toString() || "created_at",
              direction: params.direction || "DESC",
              // Optional deadline filter: "day" | "week" | "month" | "year"
              ...(params.deadline ? { deadline: params.deadline } : {}),
              // Optional type filter: "bounties" | "projects" | "grants" | "events"
              ...(params.type ? { type: params.type } : {}),
            },
          },
          signal,
        );

      if (!response.success) {
        return buildApiResponse({
          success: false,
          error: response.error || "Failed to get opportunities for you",
        });
      }

      const opportunitiesData = response.data;
      if (!opportunitiesData) {
        return buildApiResponse({
          success: false,
          error: "Invalid data format received from backend",
        });
      }

      // Map over the actual opportunities array and add platform logos
      const opportunitiesWithLogos = opportunitiesData.data.map(
        (opportunity) => ({
          ...opportunity,
          platform_logo:
            platformLogoData[
            opportunity.platform_name as keyof typeof platformLogoData
            ],
        }),
      );

      // Return the complete paginated response with updated opportunities
      const paginatedResponse: PageResponse<IOpportunity> = {
        data: opportunitiesWithLogos,
        total_pages: opportunitiesData.total_pages,
        total_count: opportunitiesData.total_count,
        page_size: opportunitiesData.page_size,
      };

      return buildApiResponse({ success: true, data: paginatedResponse });
    } catch (error) {
      return buildApiResponse({
        success: false,
        error:
          error instanceof Error
            ? error.message
            : "Network error. Please try again.",
        message: "Failed to get opportunities for you",
      });
    }
  }

  async getAll(
    params: OpportunitiesParams,
    signal?: AbortSignal,
  ): Promise<ApiResponse<PageResponse<IOpportunity>>> {
    const startTime = performance.now();
    try {
      const requestStart = performance.now();
      const response: ApiResponse<PageResponse<IOpportunity>> =
        await callBackendApi(
          {
            endpoint: BackendApiEndpoint.OPPORTUNITIES,
            method: "GET",
            params: {
              page: params.page?.toString() || "1",
              size: params.size?.toString() || "25",
              sort: params.sort?.toString() || "created_at",
              direction: params.direction || "DESC",
              // Optional deadline filter: "day" | "week" | "month" | "year"
              ...(params.deadline ? { deadline: params.deadline } : {}),
              // Optional type filter: "bounties" | "projects" | "grants" | "events"
              ...(params.type ? { type: params.type } : {}),
            },
          },
          signal,
        );
      const requestTime = performance.now() - requestStart;

      if (!response.success) {
        return buildApiResponse({
          success: false,
          error: response.error || "Failed to get opportunities",
        });
      }

      const opportunitiesData = response.data;
      if (!opportunitiesData) {
        return buildApiResponse({
          success: false,
          error: "Invalid data format received from backend",
        });
      }

      // Map over the actual opportunities array and add platform logos
      const mappingStart = performance.now();
      const opportunitiesWithLogos = opportunitiesData.data.map(
        (opportunity) => ({
          ...opportunity,
          platform_logo:
            platformLogoData[
            opportunity.platform_name as keyof typeof platformLogoData
            ],
        }),
      );
      const mappingTime = performance.now() - mappingStart;

      // Return the complete paginated response with updated opportunities
      const paginatedResponse: PageResponse<IOpportunity> = {
        data: opportunitiesWithLogos,
        total_pages: opportunitiesData.total_pages,
        total_count: opportunitiesData.total_count,
        page_size: opportunitiesData.page_size,
      };

      const totalTime = performance.now() - startTime;
      if (process.env.NODE_ENV === "development") {
        console.log(
          `[Frontend Timing] /opportunities | Network: ${requestTime.toFixed(0)}ms | ` +
          `Mapping: ${mappingTime.toFixed(0)}ms | Total: ${totalTime.toFixed(0)}ms`
        );
      }

      return buildApiResponse({ success: true, data: paginatedResponse });
    } catch (error) {
      return buildApiResponse({
        success: false,
        error:
          error instanceof Error
            ? error.message
            : "Network error. Please try again.",
        message: "Failed to get opportunities",
      });
    }
  }

  async search(
    params: OpportunitiesParams,
    signal?: AbortSignal,
  ): Promise<ApiResponse<PageResponse<IOpportunity>>> {
    const startTime = performance.now();
    try {
      const apiParams: Record<string, any> = {
        page: params.page?.toString() || "1",
        size: params.size?.toString() || "25",
        sort_by: params.sort?.toString() || "relevance",
        direction: params.direction || "DESC",
      };

      if (params.q) apiParams.q = params.q;
      if (params.location) apiParams.location = params.location;
      if (params.remote !== undefined) apiParams.remote = params.remote;
      if (params.min_reward) apiParams.min_reward = params.min_reward;
      if (params.max_reward) apiParams.max_reward = params.max_reward;
      if (params.skills && params.skills.length > 0)
        apiParams.skills = params.skills;
      if (params.deadline) apiParams.deadline = params.deadline;
      if (params.expired !== undefined) apiParams.expired = params.expired;
      if (params.currency) apiParams.currency = params.currency;
      if (params.type) apiParams.type = params.type;
      if (params.sort) apiParams.sort_by = params.sort; // Ensure sort maps to sort_by

      const response: ApiResponse<PageResponse<IOpportunity>> =
        await callBackendApi(
          {
            endpoint: BackendApiEndpoint.OPPORTUNITIES_SEARCH,
            method: "GET",
            params: apiParams as Record<string, string>,
          },
          signal,
        );

      if (!response.success) {
        return buildApiResponse({
          success: false,
          error: response.error || "Failed to search opportunities",
        });
      }

      const opportunitiesData = response.data;
      if (!opportunitiesData) {
        return buildApiResponse({
          success: false,
          error: "Invalid data format received from backend",
        });
      }

      // Map over the actual opportunities array and add platform logos
      const opportunitiesWithLogos = opportunitiesData.data.map(
        (opportunity) => ({
          ...opportunity,
          platform_logo:
            platformLogoData[
            opportunity.platform_name as keyof typeof platformLogoData
            ],
        }),
      );

      // Return the complete paginated response with updated opportunities
      const paginatedResponse: PageResponse<IOpportunity> = {
        data: opportunitiesWithLogos,
        total_pages: opportunitiesData.total_pages,
        total_count: opportunitiesData.total_count,
        page_size: opportunitiesData.page_size,
      };

      const totalTime = performance.now() - startTime;
      if (process.env.NODE_ENV === "development") {
        console.log(
          `[Frontend Timing] /search | Total: ${(totalTime/1000).toFixed(2)}s`
        );
      }

      return buildApiResponse({ success: true, data: paginatedResponse });
    } catch (error) {
      return buildApiResponse({
        success: false,
        error:
          error instanceof Error
            ? error.message
            : "Network error. Please try again.",
        message: "Failed to search opportunities",
      });
    }
  }

  async getBookmarked(
    params: OpportunitiesParams,
    signal?: AbortSignal,
  ): Promise<ApiResponse<PageResponse<IOpportunity>>> {
    try {
      const response: ApiResponse<PageResponse<IOpportunity>> =
        await callBackendApi(
          {
            endpoint: BackendApiEndpoint.OPPORTUNITIES_BOOKMARKED,
            method: "GET",
            params: {
              page: params.page?.toString() || "1",
              size: params.size?.toString() || "25",
              sort: params.sort?.toString() || "created_at",
              direction: params.direction || "DESC",
              ...(params.deadline ? { deadline: params.deadline } : {}),
              ...(params.type ? { type: params.type } : {}),
            },
          },
          signal,
        );

      if (!response.success) {
        return buildApiResponse({
          success: false,
          error: response.error || "Failed to get bookmarked opportunities",
        });
      }

      const opportunitiesData = response.data;
      if (!opportunitiesData) {
        return buildApiResponse({
          success: false,
          error: "Invalid data format received from backend",
        });
      }

      // Map over the actual opportunities array and add platform logos
      const opportunitiesWithLogos = opportunitiesData.data.map(
        (opportunity) => ({
          ...opportunity,
          platform_logo:
            platformLogoData[
            opportunity.platform_name as keyof typeof platformLogoData
            ],
        }),
      );

      // Return the complete paginated response with updated opportunities
      const paginatedResponse: PageResponse<IOpportunity> = {
        data: opportunitiesWithLogos,
        total_pages: opportunitiesData.total_pages,
        total_count: opportunitiesData.total_count,
        page_size: opportunitiesData.page_size,
      };

      return buildApiResponse({ success: true, data: paginatedResponse });
    } catch (error) {
      return buildApiResponse({
        success: false,
        error:
          error instanceof Error
            ? error.message
            : "Network error. Please try again.",
        message: "Failed to get bookmarked opportunities",
      });
    }
  }

  async bookmarkOpportunity(
    opportunityId: string,
  ): Promise<ApiResponse<{ interaction: "bookmark" | null }>> {
    try {
      const response = await callBackendApi<{ interaction: "bookmark" | null }>({
        endpoint: `/opportunities/${opportunityId}/bookmark`,
        method: "POST",
      });

      if (!response.success) {
        return buildApiResponse({
          success: false,
          error: response.error || "Failed to bookmark opportunity",
        });
      }

      return buildApiResponse({
        success: true,
        data: response.data || { interaction: null }
      });
    } catch (error) {
      return buildApiResponse({
        success: false,
        error:
          error instanceof Error
            ? error.message
            : "Network error. Please try again.",
        message: "Failed to bookmark opportunity",
      });
    }
  }

  async likeOpportunity(
    opportunityId: string,
  ): Promise<ApiResponse<{ interaction: "like" | null }>> {
    try {
      const response = await callBackendApi<{ interaction: "like" | null }>({
        endpoint: `/opportunities/${opportunityId}/like`,
        method: "POST",
      });

      if (!response.success) {
        return buildApiResponse({
          success: false,
          error: response.error || "Failed to like opportunity",
        });
      }

      return buildApiResponse({
        success: true,
        data: response.data || { interaction: null }
      });
    } catch (error) {
      return buildApiResponse({
        success: false,
        error:
          error instanceof Error
            ? error.message
            : "Network error. Please try again.",
        message: "Failed to like opportunity",
      });
    }
  }

  async dislikeOpportunity(
    opportunityId: string,
    reason?: string,
    feedbackText?: string,
  ): Promise<ApiResponse<{ interaction: "dislike" | null; dislike_reason?: string }>> {
    try {
      const response = await callBackendApi<{ interaction: "dislike" | null; dislike_reason?: string }>({
        endpoint: `/opportunities/${opportunityId}/dislike`,
        method: "POST",
        data: {
          dislike_reason: reason,
          dislike_feedback_text: feedbackText,
        },
      });

      if (!response.success) {
        return buildApiResponse({
          success: false,
          error: response.error || "Failed to dislike opportunity",
        });
      }

      return buildApiResponse({
        success: true,
        data: response.data || { interaction: null }
      });
    } catch (error) {
      return buildApiResponse({
        success: false,
        error:
          error instanceof Error
            ? error.message
            : "Network error. Please try again.",
        message: "Failed to dislike opportunity",
      });
    }
  }

  async viewOpportunity(
    slugOrId: string,
  ): Promise<ApiResponse<void>> {
    try {
      const response = await callBackendApi<void>({
        endpoint: `/opportunities/${slugOrId}/view`,
        method: "POST",
      });

      if (!response.success) {
        return buildApiResponse({
          success: false,
          error: response.error || "Failed to view opportunity",
        });
      }

      return buildApiResponse({
        success: true,
        data: response.data
      });
    } catch (error) {
      return buildApiResponse({
        success: false,
        error:
          error instanceof Error
            ? error.message
            : "Network error. Please try again.",
        message: "Failed to view opportunity",
      });
    }
  }
}
