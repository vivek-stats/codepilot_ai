import type { Metadata } from "next";
import "./globals.css";
import { SITE_URL } from "../lib/seo";
import { Providers } from "./providers";

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  title: {
    default: "CodePilot AI — Autonomous Algorithmic Practice Platform",
    template: "%s — CodePilot AI",
  },
  description:
    "Autonomous daily LeetCode practice agent featuring local Ollama code generation, Docker sandbox isolation, universal multi-language execution, and GitHub synchronization.",
  keywords: [
    "LeetCode",
    "Coding Agent",
    "Autonomous AI",
    "Docker Sandbox",
    "Algorithms",
    "Python",
    "Java",
    "C++",
    "TypeScript",
  ],
  authors: [{ name: "CodePilot AI Engineering Team" }],
  icons: {
    icon: [
      { url: "/favicon.ico", sizes: "any" },
      { url: "/favicon.svg", type: "image/svg+xml" },
    ],
    apple: [{ url: "/icon.svg", type: "image/svg+xml" }],
  },
  openGraph: {
    title: "CodePilot AI — Autonomous Algorithmic Practice Platform",
    description:
      "Autonomous daily LeetCode practice agent featuring local Ollama code generation, Docker sandbox isolation, universal multi-language execution, and GitHub synchronization.",
    url: SITE_URL,
    siteName: "CodePilot AI",
    locale: "en_US",
    type: "website",
  },
  twitter: {
    card: "summary",
    title: "CodePilot AI — Autonomous Algorithmic Practice Platform",
    description:
      "Autonomous daily LeetCode practice agent featuring local Ollama code generation, Docker sandbox isolation, and GitHub synchronization.",
  },
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        <link
          href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Playfair+Display:ital,wght@0,400;0,500;0,600;0,700;1,400&display=swap"
          rel="stylesheet"
        />
        <link rel="icon" href="/favicon.svg" type="image/svg+xml" />
        <link rel="alternate icon" href="/favicon.ico" />
      </head>
      <body>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
