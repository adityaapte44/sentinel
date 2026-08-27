"use client";

import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { SeverityBadge } from "@/components/ui/severity-badge";
import { Badge } from "@/components/ui/badge";
import {
  DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { useUpdateDefect } from "@/lib/hooks/use-defects";
import { DAMAGE_TYPE_LABELS, DEFECT_STATUS_LABELS } from "@/lib/constants";
import { formatCurrency } from "@/lib/utils";
import type { Defect, DefectStatus } from "@/lib/types";
import { useToast } from "@/components/ui/toast";

export function DefectsTable({ defects }: { defects: Defect[] }) {
  const updateDefect = useUpdateDefect();
  const { toast } = useToast();

  async function changeStatus(id: string, status: DefectStatus) {
    try {
      await updateDefect.mutateAsync({ id, payload: { status } });
      toast({ title: "Defect updated", description: DEFECT_STATUS_LABELS[status], variant: "success" });
    } catch (err) {
      toast({ title: "Update failed", description: err instanceof Error ? err.message : undefined, variant: "destructive" });
    }
  }

  const sorted = [...defects].sort((a, b) => (a.priority_rank ?? 999) - (b.priority_rank ?? 999));

  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead className="w-10">#</TableHead>
          <TableHead>Defect</TableHead>
          <TableHead>Type</TableHead>
          <TableHead>Severity</TableHead>
          <TableHead>Status</TableHead>
          <TableHead>Est. Cost</TableHead>
          <TableHead>Confidence</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {sorted.map((defect) => (
          <TableRow key={defect.id}>
            <TableCell className="text-muted-foreground">{defect.priority_rank ?? "—"}</TableCell>
            <TableCell>
              <p className="font-medium text-foreground">{defect.title}</p>
              {defect.description && <p className="mt-0.5 line-clamp-2 max-w-md text-xs text-muted-foreground">{defect.description}</p>}
              {defect.recommended_action && (
                <p className="mt-1 text-xs text-primary/90">→ {defect.recommended_action}</p>
              )}
            </TableCell>
            <TableCell className="text-muted-foreground">{DAMAGE_TYPE_LABELS[defect.damage_type]}</TableCell>
            <TableCell>
              <SeverityBadge severity={defect.severity} />
            </TableCell>
            <TableCell>
              <DropdownMenu>
                <DropdownMenuTrigger>
                  <Badge variant="outline" className="cursor-pointer">
                    {DEFECT_STATUS_LABELS[defect.status]}
                  </Badge>
                </DropdownMenuTrigger>
                <DropdownMenuContent>
                  {Object.entries(DEFECT_STATUS_LABELS).map(([value, label]) => (
                    <DropdownMenuItem key={value} onClick={() => changeStatus(defect.id, value as DefectStatus)}>
                      {label}
                    </DropdownMenuItem>
                  ))}
                </DropdownMenuContent>
              </DropdownMenu>
            </TableCell>
            <TableCell className="text-mono-tabular">{formatCurrency(defect.estimated_repair_cost_usd)}</TableCell>
            <TableCell className="text-mono-tabular text-muted-foreground">
              {defect.confidence ? `${(defect.confidence * 100).toFixed(0)}%` : "—"}
            </TableCell>
          </TableRow>
        ))}
        {sorted.length === 0 && (
          <TableRow>
            <TableCell colSpan={7} className="text-center text-muted-foreground">
              No defects detected for this inspection.
            </TableCell>
          </TableRow>
        )}
      </TableBody>
    </Table>
  );
}
