import { BulletList } from "./BulletList";

/** A small heading and its bullet list, or nothing at all when there is nothing to list. */
export function LabelledList({ label, items }: { label: string; items: string[] }) {
  if (!items.length) return null;
  return (
    <>
      <p className="label">{label}</p>
      <BulletList items={items} />
    </>
  );
}
