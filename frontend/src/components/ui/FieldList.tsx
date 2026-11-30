export interface Field {
  label: string;
  value: string;
}

/** Label and value pairs, one per row. */
export function FieldList({ fields }: { fields: Field[] }) {
  return (
    <dl className="evidence-fields">
      {fields.map(({ label, value }, i) => (
        <div key={`${label}-${i}`}>
          <dt>{label}</dt>
          <dd>{value}</dd>
        </div>
      ))}
    </dl>
  );
}
