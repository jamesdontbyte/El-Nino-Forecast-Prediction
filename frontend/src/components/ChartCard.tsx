import { useLayoutEffect, useRef, useState, type ReactNode } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { cn } from "@/lib/utils";

interface Props {
  title: string;
  description?: ReactNode;
  action?: ReactNode; // shown under the title, for example a mode badge
  loading?: boolean;
  error?: string;
  empty?: string; // a message shown instead of the chart, for example "Choose a province and crop."
  errorPrefix?: string; // "Could not load the forecast"
  skeletonClassName?: string; // height of the loading placeholder, about the chart's height
  className?: string;
  children?: ReactNode;
}

// One card for every chart: light grey, with the loading, empty and error states in one place.
export function ChartCard({
  title, description, action, loading, error, empty, errorPrefix = "Could not load", skeletonClassName = "h-64",
  className, children,
}: Props) {
  // Card resize: CSS cannot tween a height set by the content, so the content's measured height is
  // set on the wrapper, and the .t-resize transition (index.css) tweens it.
  const contentRef = useRef<HTMLDivElement>(null);
  const [contentHeight, setContentHeight] = useState<number>();
  useLayoutEffect(() => {
    const content = contentRef.current;
    if (!content) return;
    const observer = new ResizeObserver(([entry]) => setContentHeight(entry.borderBoxSize[0].blockSize));
    observer.observe(content);
    return () => observer.disconnect();
  }, []);

  return (
    <Card className={cn("bg-muted/60", className)}>
      <CardHeader>
        <CardTitle>{title}</CardTitle>
        {description && <CardDescription>{description}</CardDescription>}
        {/* Under the title, not in the corner: a long mode label would squeeze the title. */}
        {action && <div className="pt-1">{action}</div>}
      </CardHeader>
      <div className="t-resize overflow-hidden" style={{ height: contentHeight }}>
        <CardContent ref={contentRef} className="space-y-4">
          {error ? (
            <p role="alert" className="text-sm text-destructive">{errorPrefix}: {error}</p>
          ) : empty ? (
            <p className="text-sm text-muted-foreground">{empty}</p>
          ) : loading ? (
            <Skeleton className={cn("w-full rounded-lg bg-background", skeletonClassName)} />
          ) : (
            children
          )}
        </CardContent>
      </div>
    </Card>
  );
}

// White mini-tile, used under charts as the legend and for small facts.
export function Tile({ label, value, swatch, className }: {
  label: string;
  value: ReactNode;
  swatch?: string; // a colour dot next to the label
  className?: string;
}) {
  return (
    <div className={cn("rounded-lg bg-background p-3", className)}>
      <p className="flex items-center gap-1.5 text-xs text-muted-foreground">
        {swatch && <span className="inline-block size-2.5 shrink-0 rounded-full" style={{ backgroundColor: swatch }} />}
        {label}
      </p>
      <div className="mt-1 text-sm font-medium">{value}</div>
    </div>
  );
}
