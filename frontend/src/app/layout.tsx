import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "AdFlight — Amazon Sponsored Ads Creative Platform",
  description:
    "Open-source Amazon Sponsored Ads creative studio with live ad discovery, keyword-to-creative MCP insights, shareable brand approval links, and direct Amazon Ads publishing.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        <link
          href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap"
          rel="stylesheet"
        />
      </head>
      <body className="min-h-screen bg-[#F8F6F0] text-[#1C2421] selection:bg-[#0A5C36] selection:text-[#F8F6F0]">
        {children}
      </body>
    </html>
  );
}
