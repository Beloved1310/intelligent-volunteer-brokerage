/** The heart mark used in the top bar and the footer. `accent` adds the gold stroke. */
export function LogoMark({ size = 18, accent = false }: { size?: number; accent?: boolean }) {
  return (
    <svg viewBox="0 0 24 24" width={size} height={size} aria-hidden="true" focusable="false">
      <path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10Z" fill="currentColor" />
      {accent && <path d="M8 12.5h8" stroke="#E9C878" strokeWidth="1.7" strokeLinecap="round" />}
    </svg>
  );
}
