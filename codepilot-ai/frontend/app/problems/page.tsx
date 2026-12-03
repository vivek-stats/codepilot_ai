import { Metadata } from 'next';
import { createPageMetadata } from '../../lib/seo';
import { AppShell } from '../../components/AppShell';
import { ProblemsView } from '../../components/views/ProblemsView';

export const metadata: Metadata = createPageMetadata({
  title: 'Curated Problem Catalog & Empirical Matrix',
  description:
    'Browse 42 algorithmic challenges with empirical Docker test verification across Python, Java, C++, and TypeScript.',
  path: '/problems',
  isPrivate: false,
});

export default function ProblemsPage() {
  return (
    <AppShell>
      <ProblemsView />
    </AppShell>
  );
}
