import { MetadataRoute } from "next";
import basicInfo from "@/data/basic.json";

export default function robots(): MetadataRoute.Robots {
  const baseUrl = basicInfo.website;

  return {
    rules: {
      userAgent: "*",
      allow: "/",
      disallow: ["/auth", "/dashboard", "/api/"],
    },
    sitemap: `${baseUrl}/sitemap.xml`,
  };
}
