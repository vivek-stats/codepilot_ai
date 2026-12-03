import { Metadata } from 'next';
import { createPageMetadata } from '../../lib/seo';
import { AppShell } from '../../components/AppShell';
import { ReviewsView } from '../../components/views/ReviewsView';

export const metadata: Metadata = createPageMetadata({
  title: 'Pending Review Queue & Approval Gate',
  description:
    'Stage 12 safety approval gate: human review and sign-off required prior to external GitHub synchronization or LeetCode submission.',
  path: '/reviews',
  isPrivate: true,
});

export default function ReviewsPage() {
  return (
    <AppShell>
      <ReviewsView />
    </AppShell>
  );
}
