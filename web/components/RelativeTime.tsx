import { formatDistanceToNow } from "date-fns";

export function RelativeTime({ iso }: { iso: string }) {
  return (
    <time dateTime={iso} title={new Date(iso).toLocaleString()}>
      {formatDistanceToNow(new Date(iso), { addSuffix: true })}
    </time>
  );
}
