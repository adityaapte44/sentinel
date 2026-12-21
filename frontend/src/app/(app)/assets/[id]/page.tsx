"use client";

import { useParams } from "next/navigation";
import Link from "next/link";
import { MapPin, Plus } from "lucide-react";

import { Topbar } from "@/components/layout/topbar";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { SeverityBadge } from "@/components/ui/severity-badge";
import { Skeleton } from "@/components/ui/skeleton";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { RiskTrendChart } from "@/components/charts/risk-trend-chart";
import { useAsset } from "@/lib/hooks/use-assets";
import { useInspections } from "@/lib/hooks/use-inspections";
import { useDefects } from "@/lib/hooks/use-defects";
import { ASSET_TYPE_ICONS } from "@/lib/asset-icons";
import { ASSET_TYPE_LABELS, DAMAGE_TYPE_LABELS, INSPECTION_STATUS_COLOR, INSPECTION_STATUS_LABELS } from "@/lib/constants";
import { formatCurrency, formatDateTime } from "@/lib/utils";

export default function AssetDetailPage() {
  const params = useParams<{ id: string }>();
  const { data: asset, error } = useAsset(params.id);
  const { data: inspections } = useInspections({ asset_id: params.id });
  const { data: defects } = useDefects({ asset_id: params.id });

  if (error && !asset) {
    return (
      <div>
        <Topbar title="Asset" />
        <main className="p-6 text-sm text-muted-foreground">Could not load this asset: {error.message}</main>
      </div>
    );
  }

  if (!asset) {
    return (
      <div>
        <Topbar title="Asset" />
        <main className="space-y-4 p-6">
          <Skeleton className="h-32" />
          <Skeleton className="h-64" />
        </main>
      </div>
    );
  }

  const Icon = ASSET_TYPE_ICONS[asset.asset_type];
  const openDefects = (defects ?? []).filter((d) => d.status !== "repaired" && d.status !== "dismissed");

  return (
    <div>
      <Topbar
        title={asset.name}
        description={ASSET_TYPE_LABELS[asset.asset_type]}
        actions={
          <Button asChild size="sm">
            <Link href={`/inspections/new?asset_id=${asset.id}`}>
              <Plus className="h-4 w-4" /> New Inspection
            </Link>
          </Button>
        }
      />

      <main className="space-y-6 p-6">
        <Card>
          <CardContent className="flex flex-wrap items-center gap-6 p-5">
            <div className="rounded-md bg-primary/10 p-3 text-primary">
              <Icon className="h-6 w-6" />
            </div>
            <div>
              <p className="text-xs text-muted-foreground">Asset type</p>
              <p className="text-sm font-medium text-foreground">{ASSET_TYPE_LABELS[asset.asset_type]}</p>
            </div>
            {asset.address && (
              <div>
                <p className="text-xs text-muted-foreground">Location</p>
                <p className="flex items-center gap-1 text-sm font-medium text-foreground">
                  <MapPin className="h-3.5 w-3.5 text-muted-foreground" /> {asset.address}
                </p>
              </div>
            )}
            {asset.latitude && asset.longitude && (
              <div>
                <p className="text-xs text-muted-foreground">Coordinates</p>
                <p className="text-sm font-medium text-mono-tabular text-foreground">
                  {asset.latitude.toFixed(4)}, {asset.longitude.toFixed(4)}
                </p>
              </div>
            )}
            <div>
              <p className="text-xs text-muted-foreground">Open defects</p>
              <p className="text-sm font-medium text-foreground">{openDefects.length}</p>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Risk Trend</CardTitle>
          </CardHeader>
          <CardContent>
            <RiskTrendChart inspections={inspections ?? []} />
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Inspection History</CardTitle>
          </CardHeader>
          <CardContent className="p-0">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Title</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>Risk Score</TableHead>
                  <TableHead>Date</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {(inspections ?? []).map((inspection) => (
                  <TableRow key={inspection.id} className="cursor-pointer">
                    <TableCell>
                      <Link href={`/inspections/${inspection.id}`} className="font-medium text-foreground hover:text-primary">
                        {inspection.title}
                      </Link>
                    </TableCell>
                    <TableCell>
                      <Badge variant={INSPECTION_STATUS_COLOR[inspection.status] as never}>{INSPECTION_STATUS_LABELS[inspection.status]}</Badge>
                    </TableCell>
                    <TableCell className="text-mono-tabular">{inspection.overall_risk_score?.toFixed(0) ?? "—"}</TableCell>
                    <TableCell className="text-muted-foreground">{formatDateTime(inspection.created_at)}</TableCell>
                  </TableRow>
                ))}
                {(!inspections || inspections.length === 0) && (
                  <TableRow>
                    <TableCell colSpan={4} className="text-center text-muted-foreground">
                      No inspections yet for this asset.
                    </TableCell>
                  </TableRow>
                )}
              </TableBody>
            </Table>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Open Defects</CardTitle>
          </CardHeader>
          <CardContent className="p-0">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Defect</TableHead>
                  <TableHead>Type</TableHead>
                  <TableHead>Severity</TableHead>
                  <TableHead>Est. Cost</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {openDefects.map((defect) => (
                  <TableRow key={defect.id}>
                    <TableCell>
                      <Link href={`/inspections/${defect.inspection_id}`} className="font-medium text-foreground hover:text-primary">
                        {defect.title}
                      </Link>
                    </TableCell>
                    <TableCell className="text-muted-foreground">{DAMAGE_TYPE_LABELS[defect.damage_type]}</TableCell>
                    <TableCell>
                      <SeverityBadge severity={defect.severity} />
                    </TableCell>
                    <TableCell className="text-mono-tabular">{formatCurrency(defect.estimated_repair_cost_usd)}</TableCell>
                  </TableRow>
                ))}
                {openDefects.length === 0 && (
                  <TableRow>
                    <TableCell colSpan={4} className="text-center text-muted-foreground">
                      No open defects. Clean bill of health.
                    </TableCell>
                  </TableRow>
                )}
              </TableBody>
            </Table>
          </CardContent>
        </Card>
      </main>
    </div>
  );
}
