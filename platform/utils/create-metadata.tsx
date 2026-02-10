import { Metadata } from "next";
import basicInfo from "@/data/basic.json";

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
        },
      ],
      locale: "en_US",
    },
    authors: authors || basicInfo.authors,
    creator: creator || basicInfo.authors.name,
    publisher: publisher || basicInfo.authors.name,
    twitter: {
      card: "summary_large_image",
      title: finalTitle,
      description: finalDescription,
      images: [finalOgImage],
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
