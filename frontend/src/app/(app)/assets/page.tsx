"use client";

import { useState } from "react";
import Link from "next/link";
import { Search } from "lucide-react";

import { Topbar } from "@/components/layout/topbar";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { CreateAssetDialog } from "@/components/assets/create-asset-dialog";
import { useAssets } from "@/lib/hooks/use-assets";
import { ASSET_TYPE_LABELS } from "@/lib/constants";
import { ASSET_TYPE_ICONS } from "@/lib/asset-icons";
import { formatDate } from "@/lib/utils";
import type { AssetType } from "@/lib/types";
import { Badge } from "@/components/ui/badge";

export default function AssetsPage() {
  const [query, setQuery] = useState("");
  const [assetType, setAssetType] = useState<AssetType | "all">("all");
  const { data: assets, isLoading } = useAssets({ q: query || undefined, asset_type: assetType === "all" ? undefined : assetType });

  return (
    <div>
      <Topbar title="Assets" description="Every piece of infrastructure under Sentinel monitoring" actions={<CreateAssetDialog />} />

      <main className="space-y-4 p-6">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
          <div className="relative max-w-xs flex-1">
            <Search className="pointer-events-none absolute left-2.5 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
            <Input placeholder="Search assets..." className="pl-8" value={query} onChange={(e) => setQuery(e.target.value)} />
          </div>
          <Select value={assetType} onValueChange={(v) => setAssetType(v as AssetType | "all")}>
            <SelectTrigger className="w-48">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All asset types</SelectItem>
              {Object.entries(ASSET_TYPE_LABELS).map(([value, label]) => (
                <SelectItem key={value} value={value}>
                  {label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {isLoading &&
            Array.from({ length: 6 }).map((_, i) => <Skeleton key={i} className="h-36" />)}

          {!isLoading && assets?.length === 0 && (
            <p className="col-span-full py-12 text-center text-sm text-muted-foreground">
              No assets yet. Create your first asset to begin inspecting.
            </p>
          )}

          {assets?.map((asset) => {
            const Icon = ASSET_TYPE_ICONS[asset.asset_type];
            return (
              <Link key={asset.id} href={`/assets/${asset.id}`}>
                <Card className="h-full transition-colors hover:border-primary/40">
                  <CardContent className="flex h-full flex-col justify-between p-5">
                    <div>
                      <div className="flex items-start justify-between">
                        <div className="rounded-md bg-primary/10 p-2 text-primary">
                          <Icon className="h-4 w-4" />
                        </div>
                        {asset.critical_defect_count > 0 && <Badge variant="critical">{asset.critical_defect_count} critical</Badge>}
                      </div>
                      <p className="mt-3 text-sm font-semibold text-foreground">{asset.name}</p>
                      <p className="text-xs text-muted-foreground">{ASSET_TYPE_LABELS[asset.asset_type]}</p>
                    </div>
                    <div className="mt-4 flex items-center justify-between border-t border-border pt-3 text-xs text-muted-foreground">
                      <span>{asset.open_defect_count} open defects</span>
                      <span>{asset.last_inspection_at ? formatDate(asset.last_inspection_at) : "Never inspected"}</span>
                    </div>
                  </CardContent>
                </Card>
              </Link>
            );
          })}
        </div>
      </main>
    </div>
  );
}
