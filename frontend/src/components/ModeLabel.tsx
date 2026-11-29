// The plain mode label the back end sends with every result, for example
// "Average of past El Niño years (1982-2026), not a forecast" (specs/connected-inputs.md).
function ModeLabel({ label }: { label: string }) {
  return <p className="inline-block rounded bg-blue-50 px-2 py-1 text-sm font-medium text-blue-900">{label}</p>
}

export default ModeLabel
