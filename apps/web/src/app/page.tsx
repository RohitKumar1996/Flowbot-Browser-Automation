import Link from 'next/link';

export default function HomePage() {
  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-semibold">Welcome</h1>
      <p className="text-muted">
        Record workflows with the Chrome extension, then run them on a schedule. When the target
        site changes, the repair agent reads the live DOM and patches the workflow automatically.
      </p>
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <Link
          href="/workflows"
          className="block rounded-lg border border-border bg-surface p-6 no-underline hover:border-accent"
        >
          <div className="text-lg font-medium text-text">Workflows →</div>
          <div className="text-sm text-muted">See your saved workflows and version history.</div>
        </Link>
        <Link
          href="/runs"
          className="block rounded-lg border border-border bg-surface p-6 no-underline hover:border-accent"
        >
          <div className="text-lg font-medium text-text">Runs →</div>
          <div className="text-sm text-muted">Live and historical run logs.</div>
        </Link>
      </div>
    </div>
  );
}
