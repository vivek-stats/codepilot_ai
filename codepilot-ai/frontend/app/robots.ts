import { MetadataRoute } from 'next';
import { SITE_URL } from '../lib/seo';

export default function robots(): MetadataRoute.Robots {
  return {
    rules: [
      {
        userAgent: '*',
        allow: ['/', '/problems', '/privacy', '/terms'],
        disallow: [
          '/api/',
          '/dashboard',
          '/practice',
          '/runs',
          '/reviews',
          '/analytics',
          '/integrations',
          '/settings',
        ],
      },
    ],
    sitemap: `${SITE_URL}/sitemap.xml`,
  };
}
