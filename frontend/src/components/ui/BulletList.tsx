interface BulletListProps {
  items?: string[] | null;
  className?: string;
  empty?: string;
}

export function BulletList({ items, className, empty = "None." }: BulletListProps) {
  if (!items?.length) return <p className="muted">{empty}</p>;
  return <ul className={className}>{items.map((item, i) => <li key={i}>{item}</li>)}</ul>;
}
