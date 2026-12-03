import { Metadata } from 'next';
import { createPageMetadata } from '../lib/seo';
import { AppShell } from '../components/AppShell';
import { DashboardView } from '../components/views/DashboardView';

export const metadata: Metadata = createPageMetadata({
  title: 'Autonomous Algorithmic Practice Platform',
  description:
    'Universal daily LeetCode practice agent featuring local Ollama code generation, Docker sandbox isolation, universal multi-language execution, and GitHub synchronization.',
  path: '/',
  isPrivate: false,
});

export default function HomePage() {
  return (
    <AppShell>
      <DashboardView />
    </AppShell>
  );
}
