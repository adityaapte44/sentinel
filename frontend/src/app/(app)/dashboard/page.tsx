"use client";

import Link from "next/link";
import { AlertTriangle, Boxes, ClipboardList, Gauge, Plus } from "lucide-react";

import { Topbar } from "@/components/layout/topbar";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { SeverityDonut } from "@/components/charts/severity-donut";
import { DefectTypeChart } from "@/components/charts/defect-type-chart";
import { useDashboardSummary } from "@/lib/hooks/use-dashboard";
import { useAssets } from "@/lib/hooks/use-assets";
import { useInspections } from "@/lib/hooks/use-inspections";
import { INSPECTION_STATUS_COLOR, INSPECTION_STATUS_LABELS } from "@/lib/constants";
import { Badge } from "@/components/ui/badge";
import { formatDateTime } from "@/lib/utils";

function KpiCard({ icon: Icon, label, value, hint }: { icon: React.ComponentType<{ className?: string }>; label: string; value: string; hint?: string }) {
  return (
    <Card>
      <CardContent className="flex items-start justify-between p-5">
        <div>
          <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">{label}</p>
          <p className="mt-2 text-2xl font-semibold text-mono-tabular text-foreground">{value}</p>
          {hint && <p className="mt-1 text-xs text-muted-foreground">{hint}</p>}
        </div>
        <div className="rounded-md bg-primary/10 p-2 text-primary">
          <Icon className="h-4 w-4" />
        </div>
      </CardContent>
    </Card>
  );
}

export default function DashboardPage() {
  const { data: summary, isLoading } = useDashboardSummary();
  const { data: assets } = useAssets();
  const { data: inspections } = useInspections();

  const topRiskAssets = [...(assets ?? [])]
    .filter((a) => a.risk_score !== null)
    .sort((a, b) => (b.risk_score ?? 0) - (a.risk_score ?? 0))
    .slice(0, 5);

  return (
    <div>
      <Topbar
        title="Overview"
        description="Fleet-wide inspection health"
        actions={
          <Button asChild size="sm">
            <Link href="/inspections/new">
              <Plus className="h-4 w-4" /> New Inspection
            </Link>
          </Button>
        }
      />

      <main className="space-y-6 p-6">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {isLoading ? (
            Array.from({ length: 4 }).map((_, i) => <Skeleton key={i} className="h-24" />)
          ) : (
            <>
              <KpiCard icon={Boxes} label="Monitored Assets" value={String(summary?.total_assets ?? 0)} />
              <KpiCard icon={ClipboardList} label="Total Inspections" value={String(summary?.total_inspections ?? 0)} />
              <KpiCard
                icon={AlertTriangle}
                label="Open Defects"
                value={String(summary?.open_defects ?? 0)}
                hint={`${summary?.critical_defects ?? 0} critical`}
              />
              <KpiCard
                icon={Gauge}
                label="Avg. Risk Score"
                value={summary?.avg_risk_score !== null && summary?.avg_risk_score !== undefined ? summary.avg_risk_score.toFixed(0) : "—"}
                hint="out of 100"
              />
            </>
          )}
        </div>

        <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
          <Card className="lg:col-span-1">
            <CardHeader>
              <CardTitle>Defects by Severity</CardTitle>
            </CardHeader>
            <CardContent>
              <SeverityDonut data={summary?.defects_by_severity ?? {}} />
            </CardContent>
          </Card>

          <Card className="lg:col-span-2">
            <CardHeader>
              <CardTitle>Top Defect Types</CardTitle>
            </CardHeader>
            <CardContent>
              <DefectTypeChart data={summary?.defects_by_type ?? {}} />
            </CardContent>
          </Card>
        </div>

        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          <Card>
            <CardHeader>
              <CardTitle>Highest Risk Assets</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              {topRiskAssets.length === 0 && <p className="text-xs text-muted-foreground">No risk data yet.</p>}
              {topRiskAssets.map((asset) => (
                <Link
                  key={asset.id}
                  href={`/assets/${asset.id}`}
                  className="flex items-center justify-between rounded-md border border-border px-3 py-2 hover:border-primary/40 hover:bg-secondary/40"
                >
                  <div>
                    <p className="text-sm font-medium text-foreground">{asset.name}</p>
                    <p className="text-xs text-muted-foreground">{asset.critical_defect_count} critical · {asset.open_defect_count} open</p>
                  </div>
                  <span className="text-sm font-semibold text-mono-tabular text-foreground">{asset.risk_score?.toFixed(0)}</span>
                </Link>
              ))}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Recent Inspections</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              {(inspections ?? []).slice(0, 5).map((inspection) => (
                <Link
                  key={inspection.id}
                  href={`/inspections/${inspection.id}`}
                  className="flex items-center justify-between rounded-md border border-border px-3 py-2 hover:border-primary/40 hover:bg-secondary/40"
                >
                  <div>
                    <p className="text-sm font-medium text-foreground">{inspection.title}</p>
                    <p className="text-xs text-muted-foreground">{formatDateTime(inspection.created_at)}</p>
                  </div>
                  <Badge variant={INSPECTION_STATUS_COLOR[inspection.status] as never}>
                    {INSPECTION_STATUS_LABELS[inspection.status]}
                  </Badge>
                </Link>
              ))}
              {(!inspections || inspections.length === 0) && <p className="text-xs text-muted-foreground">No inspections yet.</p>}
            </CardContent>
          </Card>
        </div>
      </main>
    </div>
  );
}
