import type { Metadata } from "next";
import "./globals.css";

import { fontClassName } from "@/components/fonts";
import { constructMetaData } from "@/utils/create-metadata";
import Providers from "@/providers";


export const metadata: Metadata = constructMetaData();


export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="en"
      suppressHydrationWarning
    >
      <body
        className={fontClassName}
      >
        <Providers>
          {children}
        </Providers>
      </body>
    </html>
  );
}
