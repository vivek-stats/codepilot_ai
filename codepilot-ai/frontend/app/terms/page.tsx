import { Metadata } from 'next';
import { createPageMetadata } from '../../lib/seo';
import { AppShell } from '../../components/AppShell';
import { TermsView } from '../../components/views/TermsView';

export const metadata: Metadata = createPageMetadata({
  title: 'Terms of Service & Licensing',
  description:
    'CodePilot AI open-source terms of service, MIT license, local execution terms, and third-party platform acceptable use policies.',
  path: '/terms',
  isPrivate: false,
});

export default function TermsPage() {
  return (
    <AppShell>
      <TermsView />
    </AppShell>
  );
}
