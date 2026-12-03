import { Metadata } from 'next';
import { createPageMetadata } from '../../lib/seo';
import { AppShell } from '../../components/AppShell';
import { IntegrationsView } from '../../components/views/IntegrationsView';

export const metadata: Metadata = createPageMetadata({
  title: 'Platform Integrations & Authentication',
  description:
    'Connect and synchronize verified algorithmic solutions with GitHub repositories and authenticated LeetCode sessions with local credential storage.',
  path: '/integrations',
  isPrivate: true,
});

export default function IntegrationsPage() {
  return (
    <AppShell>
      <IntegrationsView />
    </AppShell>
  );
}
