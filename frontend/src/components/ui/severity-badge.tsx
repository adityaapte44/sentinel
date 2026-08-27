import { Badge } from "@/components/ui/badge";
import type { Severity } from "@/lib/types";
import { cn } from "@/lib/utils";

const DOT_COLOR: Record<Severity, string> = {
  low: "bg-severity-low",
  medium: "bg-severity-medium",
  high: "bg-severity-high",
  critical: "bg-severity-critical",
};

export function SeverityBadge({ severity, className }: { severity: Severity; className?: string }) {
  return (
    <Badge variant={severity} className={cn("uppercase tracking-wide", className)}>
      <span className={cn("h-1.5 w-1.5 rounded-full", DOT_COLOR[severity])} />
      {severity}
    </Badge>
  );
}
