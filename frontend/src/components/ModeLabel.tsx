import { Badge } from "@/components/ui/badge";

// The plain mode label the back end sends with every result, for example
// "Average of past El Niño years (1982-2026), not a forecast" (specs/connected-inputs.md).
function ModeLabel({ label }: { label: string }) {
  return <Badge variant="secondary" className="h-auto whitespace-normal">{label}</Badge>;
}

export default ModeLabel;
