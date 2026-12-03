import { Metadata } from 'next';
import { createPageMetadata } from '../../lib/seo';
import { AppShell } from '../../components/AppShell';
import { PrivacyView } from '../../components/views/PrivacyView';

export const metadata: Metadata = createPageMetadata({
  title: 'Privacy Policy & Local Data Security',
  description:
    'CodePilot AI privacy policy and security guarantees: 100% local Ollama inference, local encrypted credential vault, and zero third-party telemetry.',
  path: '/privacy',
  isPrivate: false,
});

export default function PrivacyPage() {
  return (
    <AppShell>
      <PrivacyView />
    </AppShell>
  );
}
