import Link from "next/link";

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action?: { label: string; href: string };
}) {
  return (
    <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-border bg-bg-subtle/50 px-6 py-16 text-center">
      <div className="mb-4 flex size-12 items-center justify-center rounded-full bg-bg-muted">
        <svg
          xmlns="http://www.w3.org/2000/svg"
          fill="none"
          viewBox="0 0 24 24"
          strokeWidth={1.5}
          stroke="currentColor"
          className="size-6 text-fg-subtle"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            d="M8.25 7.5V6.108c0-1.135.845-2.098 1.976-2.192.353-.03.71-.052 1.067-.067a.75.75 0 0 1 .67.378l.952 1.428a.75.75 0 0 0 .67.378l1.067.066c1.131.094 1.976 1.057 1.976 2.192V7.5"
          />
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            d="M16.5 7.5h-9a3 3 0 0 0-3 3v6.75a3 3 0 0 0 3 3h9a3 3 0 0 0 3-3V10.5a3 3 0 0 0-3-3Z"
          />
        </svg>
      </div>
      <h3 className="text-base font-semibold tracking-tight">{title}</h3>
      <p className="mt-1 max-w-sm text-sm text-fg-muted">{description}</p>
      {action && (
        <Link
          href={action.href}
          className="mt-4 inline-flex items-center rounded-md bg-accent px-3 py-1.5 text-sm font-medium text-accent-fg shadow-sm transition hover:bg-accent-hover"
        >
          {action.label}
        </Link>
      )}
    </div>
  );
}
