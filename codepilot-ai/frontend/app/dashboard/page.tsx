import { Metadata } from 'next';
import { createPageMetadata } from '../../lib/seo';
import { AppShell } from '../../components/AppShell';
import { DashboardView } from '../../components/views/DashboardView';

export const metadata: Metadata = createPageMetadata({
  title: 'Autonomous Practice Dashboard',
  description:
    'Persistent 09:00 IST daily scheduler, local Ollama intelligence, and Docker-isolated test verification for algorithmic practice.',
  path: '/dashboard',
  isPrivate: true,
});

export default function DashboardPage() {
  return (
    <AppShell>
      <DashboardView />
    </AppShell>
  );
}
