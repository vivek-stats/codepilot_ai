import { Suspense } from 'react';
import { Metadata } from 'next';
import { createPageMetadata } from '../../lib/seo';
import { AppShell } from '../../components/AppShell';
import { PracticeView } from '../../components/views/PracticeView';

export const metadata: Metadata = createPageMetadata({
  title: 'Practice Workspace & Execution Engine',
  description:
    'Interactive algorithm synthesizer powered by local Ollama qwen2.5-coder:3b, Docker test sandbox, and bounded self-repair.',
  path: '/practice',
  isPrivate: true,
});

export default function PracticePage() {
  return (
    <AppShell>
      <Suspense
        fallback={
          <div className="p-8 text-center text-xs font-mono text-[#6E6866]">
            Loading Practice Workspace...
          </div>
        }
      >
        <PracticeView />
      </Suspense>
    </AppShell>
  );
}
