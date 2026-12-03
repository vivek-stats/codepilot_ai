import type { Metadata } from 'next';

export const SITE_URL = process.env.NEXT_PUBLIC_SITE_URL || 'https://codepilot.ai';

export interface PageMetadataOptions {
  title: string;
  description: string;
  path: string;
  isPrivate?: boolean;
}

/**
 * Creates standardized, accessible, and strictly canonical Next.js Metadata.
 * Ensures consistent Open Graph, Twitter cards, and prevents private dashboard indexing.
 */
export function createPageMetadata({
  title,
  description,
  path,
  isPrivate = false,
}: PageMetadataOptions): Metadata {
  const cleanPath = path.startsWith('/') ? path : `/${path}`;
  const canonicalUrl = `${SITE_URL}${cleanPath}`;
  const fullTitle = `${title} — CodePilot AI`;

  return {
    title: fullTitle,
    description,
    metadataBase: new URL(SITE_URL),
    alternates: {
      canonical: canonicalUrl,
    },
    robots: isPrivate
      ? {
          index: false,
          follow: false,
          nocache: true,
          googleBot: {
            index: false,
            follow: false,
          },
        }
      : {
          index: true,
          follow: true,
          googleBot: {
            index: true,
            follow: true,
            'max-video-preview': -1,
            'max-image-preview': 'large',
            'max-snippet': -1,
          },
        },
    openGraph: {
      title: fullTitle,
      description,
      url: canonicalUrl,
      siteName: 'CodePilot AI',
      locale: 'en_US',
      type: 'website',
      images: [
        {
          url: `${SITE_URL}/icon.svg`,
          width: 512,
          height: 512,
          alt: 'CodePilot AI — Autonomous Algorithmic Practice Platform',
        },
      ],
    },
    twitter: {
      card: 'summary',
      title: fullTitle,
      description,
      images: [`${SITE_URL}/icon.svg`],
    },
    icons: {
      icon: [
        { url: '/favicon.ico', sizes: 'any' },
        { url: '/favicon.svg', type: 'image/svg+xml' },
      ],
      apple: [{ url: '/icon.svg', type: 'image/svg+xml' }],
    },
  };
}
