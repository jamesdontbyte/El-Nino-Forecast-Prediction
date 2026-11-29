import type { ReactNode } from "react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";

export type Tone = "good" | "bad" | "neutral";

const toneClasses: Record<Tone, string> = {
  good: "bg-green-100 text-green-800 dark:bg-green-950 dark:text-green-300",
  bad: "bg-red-100 text-red-800 dark:bg-red-950 dark:text-red-300",
  neutral: "bg-background text-foreground",
};

interface Props {
  title: string;
  subtitle?: string; // which quarter or month the number is for
  value?: ReactNode;
  badge?: { text: string; tone: Tone; label: string }; // label is read out for screen readers
  loading?: boolean;
  error?: string;
  empty?: string;
  children?: ReactNode; // optional sparkline
}

// Summary tile: a big number, a pill badge for the change, and an optional sparkline.
export function KpiCard({ title, subtitle, value, badge, loading, error, empty, children }: Props) {
  return (
    <Card size="sm" className="bg-muted/60">
      <CardHeader>
        <CardDescription>{title}</CardDescription>
        {subtitle && !loading && !error && !empty && (
          <p className="text-xs text-muted-foreground">{subtitle}</p>
        )}
      </CardHeader>
      <CardContent className="space-y-2">
        {error ? (
          <p role="alert" className="text-sm text-destructive">Could not load: {error}</p>
        ) : empty ? (
          <p className="text-sm text-muted-foreground">{empty}</p>
        ) : loading ? (
          <Skeleton className="h-9 w-28 bg-background" />
        ) : (
          <>
            <div className="flex flex-wrap items-center gap-2">
              <CardTitle className="text-3xl font-semibold tabular-nums">{value}</CardTitle>
              {badge && (
                <Badge className={`rounded-full ${toneClasses[badge.tone]}`} aria-label={badge.label}>
                  {badge.text}
                </Badge>
              )}
            </div>
            {children}
          </>
        )}
      </CardContent>
    </Card>
  );
}
