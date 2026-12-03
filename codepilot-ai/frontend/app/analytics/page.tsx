import { Metadata } from 'next';
import { createPageMetadata } from '../../lib/seo';
import { AppShell } from '../../components/AppShell';
import { AnalyticsView } from '../../components/views/AnalyticsView';

export const metadata: Metadata = createPageMetadata({
  title: 'Curriculum Analytics & Benchmarks',
  description:
    'Topic mastery breakdown, empirical cross-language benchmarks, Docker sandbox isolation statistics, and spaced revision scheduling.',
  path: '/analytics',
  isPrivate: true,
});

export default function AnalyticsPage() {
  return (
    <AppShell>
      <AnalyticsView />
    </AppShell>
  );
}
