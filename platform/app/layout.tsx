import type { Metadata } from "next";
import "./globals.css";

import { fontClassName } from "@/components/fonts";
import { constructMetaData } from "@/utils/create-metadata";


export const metadata: Metadata = constructMetaData();


export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body
        className={fontClassName}
      >
        {children}
      </body>
    </html>
  );
}
