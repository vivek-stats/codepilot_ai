import { Metadata } from 'next';
import { createPageMetadata } from '../../lib/seo';
import { AppShell } from '../../components/AppShell';
import { RunsView } from '../../components/views/RunsView';

export const metadata: Metadata = createPageMetadata({
  title: 'Execution History & Audit Log',
  description:
    'Complete execution records, assertion counts, container outputs, and platform synchronization status for synthesized algorithmic solutions.',
  path: '/runs',
  isPrivate: true,
});

export default function RunsPage() {
  return (
    <AppShell>
      <RunsView />
    </AppShell>
  );
}
