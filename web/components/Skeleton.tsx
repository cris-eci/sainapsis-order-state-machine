import { clsx } from "clsx";

export function Skeleton({ className }: { className?: string }) {
  return (
    <div className={clsx("animate-pulse rounded-md bg-bg-muted", className)} />
  );
}

export function OrderCardSkeleton() {
  return (
    <div className="rounded-xl border border-border bg-bg-subtle/30 p-4">
      <div className="flex items-start justify-between">
        <div className="space-y-2">
          <Skeleton className="h-3 w-24" />
          <Skeleton className="h-6 w-20" />
        </div>
        <Skeleton className="h-5 w-16" />
      </div>
      <Skeleton className="mt-4 h-3 w-32" />
    </div>
  );
}
