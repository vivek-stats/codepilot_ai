import { Metadata } from 'next';
import { createPageMetadata } from '../../lib/seo';
import { AppShell } from '../../components/AppShell';
import { SettingsView } from '../../components/views/SettingsView';

export const metadata: Metadata = createPageMetadata({
  title: 'System Settings & Scheduler',
  description:
    'Persistent 09:00 Asia/Kolkata daily scheduler configuration, practice preferences, runtime diagnostics, and pipeline lock recovery.',
  path: '/settings',
  isPrivate: true,
});

export default function SettingsPage() {
  return (
    <AppShell>
      <SettingsView />
    </AppShell>
  );
}
