import { Metadata, Viewport } from "next";
import basicInfo from "@/data/basic.json";

export function constructViewport(themeColor: string = "#2563eb"): Viewport {
  return {
    themeColor: themeColor,
    width: "device-width",
    initialScale: 1,
    maximumScale: 1,
  };
}

export function constructMetaData({
  title,
  description,
  authors,
  ogImage,
  creator,
  publisher,
  url,
  keywords,
  type = "website",
  label1,
  data1,
  label2,
  data2,
  publishedTime,
  section,
}: {
  title?: string;
  description?: string;
  authors?: { name: string; url: string };
  ogImage?: string;
  creator?: string;
  publisher?: string;
  url?: string;
  keywords?: string;
  type?: "website" | "article";
  label1?: string;
  data1?: string;
  label2?: string;
  data2?: string;
  publishedTime?: string;
  section?: string;
} = {}): Metadata {
  const finalTitle = title || `${basicInfo.name} - ${basicInfo.title}`;
  const finalDescription = description || basicInfo.description;
  const finalUrl = url || basicInfo.website;
  const finalOgImage = ogImage || `${basicInfo.website}/og-image.png`;

  return {
    title: finalTitle,
    description: finalDescription,
    keywords: keywords,
    metadataBase: new URL(basicInfo.website),
    alternates: {
      canonical: url || basicInfo.website,
    },
    icons: {
      icon: "/favicon.ico?v=1",
      apple: "/apple-touch-icon.png?v=1",
      shortcut: "/favicon-16x16.png?v=1",
    },
    manifest: "/site.webmanifest",
    openGraph: {
      type: type,
      url: finalUrl,
      title: finalTitle,
      description: finalDescription,
      siteName: basicInfo.name,
      images: [
        {
          url: finalOgImage,
          width: 1200,
          height: 630,
          alt: finalTitle,
          type: "image/png",
        },
      ],
      locale: "en_US",
      ...(type === "article" && {
        publishedTime: publishedTime,
        authors: authors ? [authors.url] : [basicInfo.authors.url],
        section: section,
      }),
    },
    authors: authors || basicInfo.authors,
    creator: creator || basicInfo.authors.name,
    publisher: publisher || basicInfo.authors.name,
    twitter: {
      card: "summary_large_image",
      title: finalTitle,
      description: finalDescription,
      images: [
        {
          url: finalOgImage,
          width: 1200,
          height: 630,
          alt: finalTitle,
        },
      ],
      creator: basicInfo.socials.twitter_handle,
      site: basicInfo.socials.twitter_handle,
    },
    appleWebApp: {
      title: basicInfo.name,
      statusBarStyle: "default",
      capable: true,
    },
    other: {
      "whatsapp-author": basicInfo.name,
      "og:logo": `${basicInfo.website}/assets/logo.png`,
      "og:image:width": "1200",
      "og:image:height": "630",
      "og:image:type": "image/png",
      ...(label1 && data1 && { "twitter:label1": label1, "twitter:data1": data1 }),
      ...(label2 && data2 && { "twitter:label2": label2, "twitter:data2": data2 }),
      ...(publishedTime && { "article:published_time": publishedTime }),
      ...(section && { "article:section": section }),
    },
    robots: {
      index: true,
      follow: true,
      googleBot: {
        index: true,
        follow: true,
        "max-video-preview": -1,
        "max-image-preview": "large",
        "max-snippet": -1,
      },
    },
    verification: {
      // Add Google Search Console verification if needed
      google: process.env.NEXT_PUBLIC_GA_ID || "G-BYRYQ8Q52L",
    },
  };
}
