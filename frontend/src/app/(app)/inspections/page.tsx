"use client";

import { useState } from "react";
import Link from "next/link";
import { Plus } from "lucide-react";

import { Topbar } from "@/components/layout/topbar";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { useInspections } from "@/lib/hooks/use-inspections";
import { useAssets } from "@/lib/hooks/use-assets";
import { INSPECTION_STATUS_COLOR, INSPECTION_STATUS_LABELS } from "@/lib/constants";
import { formatDateTime } from "@/lib/utils";
import type { InspectionStatus } from "@/lib/types";

export default function InspectionsPage() {
  const [statusFilter, setStatusFilter] = useState<InspectionStatus | "all">("all");
  const { data: inspections, isLoading } = useInspections({
    status_filter: statusFilter === "all" ? undefined : statusFilter,
  });
  const { data: assets } = useAssets();
  const assetById = new Map((assets ?? []).map((a) => [a.id, a]));

  return (
    <div>
      <Topbar
        title="Inspections"
        description="Every drone, phone, robot, and photo-based inspection run"
        actions={
          <Button asChild size="sm">
            <Link href="/inspections/new">
              <Plus className="h-4 w-4" /> New Inspection
            </Link>
          </Button>
        }
      />

      <main className="space-y-4 p-6">
        <Select value={statusFilter} onValueChange={(v) => setStatusFilter(v as InspectionStatus | "all")}>
          <SelectTrigger className="w-48">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All statuses</SelectItem>
            {Object.entries(INSPECTION_STATUS_LABELS).map(([value, label]) => (
              <SelectItem key={value} value={value}>
                {label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>

        <Card>
          <CardContent className="p-0">
            {isLoading ? (
              <div className="space-y-2 p-5">
                {Array.from({ length: 5 }).map((_, i) => (
                  <Skeleton key={i} className="h-10" />
                ))}
              </div>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Title</TableHead>
                    <TableHead>Asset</TableHead>
                    <TableHead>Status</TableHead>
                    <TableHead>Risk Score</TableHead>
                    <TableHead>Created</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {inspections?.map((inspection) => (
                    <TableRow key={inspection.id}>
                      <TableCell>
                        <Link href={`/inspections/${inspection.id}`} className="font-medium text-foreground hover:text-primary">
                          {inspection.title}
                        </Link>
                      </TableCell>
                      <TableCell className="text-muted-foreground">
                        {assetById.get(inspection.asset_id)?.name ?? "—"}
                      </TableCell>
                      <TableCell>
                        <Badge variant={INSPECTION_STATUS_COLOR[inspection.status] as never}>
                          {INSPECTION_STATUS_LABELS[inspection.status]}
                        </Badge>
                      </TableCell>
                      <TableCell className="text-mono-tabular">{inspection.overall_risk_score?.toFixed(0) ?? "—"}</TableCell>
                      <TableCell className="text-muted-foreground">{formatDateTime(inspection.created_at)}</TableCell>
                    </TableRow>
                  ))}
                  {inspections?.length === 0 && (
                    <TableRow>
                      <TableCell colSpan={5} className="text-center text-muted-foreground">
                        No inspections match this filter.
                      </TableCell>
                    </TableRow>
                  )}
                </TableBody>
              </Table>
            )}
          </CardContent>
        </Card>
      </main>
    </div>
  );
}
