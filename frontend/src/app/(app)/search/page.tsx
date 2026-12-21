"use client";

import { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { Download } from "lucide-react";

import { Topbar } from "@/components/layout/topbar";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Badge } from "@/components/ui/badge";
import { useToast } from "@/components/ui/toast";
import { SeverityBadge } from "@/components/ui/severity-badge";
import { api } from "@/lib/api";
import { useAssets } from "@/lib/hooks/use-assets";
import { exportDefectsCsv } from "@/lib/hooks/use-dashboard";
import { DAMAGE_TYPE_LABELS, DOCUMENT_TYPE_LABELS, INSPECTION_STATUS_COLOR, INSPECTION_STATUS_LABELS } from "@/lib/constants";
import { formatCurrency, formatDateTime } from "@/lib/utils";
import type { DamageType, Defect, Inspection, Severity } from "@/lib/types";

export default function SearchPage() {
  const { toast } = useToast();
  const { data: assets } = useAssets();
  const [assetId, setAssetId] = useState<string>("all");
  const [damageType, setDamageType] = useState<DamageType | "all">("all");
  const [severity, setSeverity] = useState<Severity | "all">("all");

  const { data: inspections } = useQuery({
    queryKey: ["search", "inspections", assetId],
    queryFn: () => api.get<Inspection[]>(`/search/inspections${assetId !== "all" ? `?asset_id=${assetId}` : ""}`),
  });

  const { data: defects } = useQuery({
    queryKey: ["search", "defects", assetId, damageType, severity],
    queryFn: () => {
      const params = new URLSearchParams();
      if (assetId !== "all") params.set("asset_id", assetId);
      if (damageType !== "all") params.set("damage_type", damageType);
      if (severity !== "all") params.set("severity", severity);
      return api.get<Defect[]>(`/search/defects?${params.toString()}`);
    },
  });

  const assetById = new Map((assets ?? []).map((a) => [a.id, a]));

  void DOCUMENT_TYPE_LABELS; // reserved for future document search tab

  return (
    <div>
      <Topbar
        title="Search"
        description="Find inspections and defects across your entire fleet"
        actions={
          <Button variant="outline" size="sm" onClick={() =>
              exportDefectsCsv().catch((err: Error) =>
                toast({ title: "Export failed", description: err.message, variant: "destructive" })
              )
            }>
            <Download className="h-4 w-4" /> Export CSV
          </Button>
        }
      />

      <main className="space-y-4 p-6">
        <div className="flex flex-wrap gap-3">
          <Select value={assetId} onValueChange={setAssetId}>
            <SelectTrigger className="w-56">
              <SelectValue placeholder="Asset" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All assets</SelectItem>
              {assets?.map((a) => (
                <SelectItem key={a.id} value={a.id}>
                  {a.name}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
          <Select value={damageType} onValueChange={(v) => setDamageType(v as DamageType | "all")}>
            <SelectTrigger className="w-56">
              <SelectValue placeholder="Damage type" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All damage types</SelectItem>
              {Object.entries(DAMAGE_TYPE_LABELS).map(([value, label]) => (
                <SelectItem key={value} value={value}>
                  {label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
          <Select value={severity} onValueChange={(v) => setSeverity(v as Severity | "all")}>
            <SelectTrigger className="w-44">
              <SelectValue placeholder="Severity" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All severities</SelectItem>
              {["low", "medium", "high", "critical"].map((s) => (
                <SelectItem key={s} value={s}>
                  {s.charAt(0).toUpperCase() + s.slice(1)}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        <Tabs defaultValue="defects">
          <TabsList>
            <TabsTrigger value="defects">Defects ({defects?.length ?? 0})</TabsTrigger>
            <TabsTrigger value="inspections">Inspections ({inspections?.length ?? 0})</TabsTrigger>
          </TabsList>

          <TabsContent value="defects">
            <Card>
              <CardContent className="p-0">
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Defect</TableHead>
                      <TableHead>Asset</TableHead>
                      <TableHead>Type</TableHead>
                      <TableHead>Severity</TableHead>
                      <TableHead>Est. Cost</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {defects?.map((d) => (
                      <TableRow key={d.id}>
                        <TableCell>
                          <Link href={`/inspections/${d.inspection_id}`} className="font-medium text-foreground hover:text-primary">
                            {d.title}
                          </Link>
                        </TableCell>
                        <TableCell className="text-muted-foreground">{assetById.get(d.asset_id)?.name ?? "—"}</TableCell>
                        <TableCell className="text-muted-foreground">{DAMAGE_TYPE_LABELS[d.damage_type]}</TableCell>
                        <TableCell>
                          <SeverityBadge severity={d.severity} />
                        </TableCell>
                        <TableCell className="text-mono-tabular">{formatCurrency(d.estimated_repair_cost_usd)}</TableCell>
                      </TableRow>
                    ))}
                    {defects?.length === 0 && (
                      <TableRow>
                        <TableCell colSpan={5} className="text-center text-muted-foreground">
                          No defects match these filters.
                        </TableCell>
                      </TableRow>
                    )}
                  </TableBody>
                </Table>
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="inspections">
            <Card>
              <CardContent className="p-0">
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Title</TableHead>
                      <TableHead>Asset</TableHead>
                      <TableHead>Status</TableHead>
                      <TableHead>Date</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {inspections?.map((i) => (
                      <TableRow key={i.id}>
                        <TableCell>
                          <Link href={`/inspections/${i.id}`} className="font-medium text-foreground hover:text-primary">
                            {i.title}
                          </Link>
                        </TableCell>
                        <TableCell className="text-muted-foreground">{assetById.get(i.asset_id)?.name ?? "—"}</TableCell>
                        <TableCell>
                          <Badge variant={INSPECTION_STATUS_COLOR[i.status] as never}>{INSPECTION_STATUS_LABELS[i.status]}</Badge>
                        </TableCell>
                        <TableCell className="text-muted-foreground">{formatDateTime(i.created_at)}</TableCell>
                      </TableRow>
                    ))}
                    {inspections?.length === 0 && (
                      <TableRow>
                        <TableCell colSpan={4} className="text-center text-muted-foreground">
                          No inspections match these filters.
                        </TableCell>
                      </TableRow>
                    )}
                  </TableBody>
                </Table>
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </main>
    </div>
  );
}
