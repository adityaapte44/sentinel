"use client";

import { useEffect } from "react";
import { useParams } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";
import { Download, Loader2 } from "lucide-react";

import { Topbar } from "@/components/layout/topbar";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Progress } from "@/components/ui/progress";
import { useToast } from "@/components/ui/toast";
import { FrameExplorer } from "@/components/inspections/frame-explorer";
import { DefectsTable } from "@/components/inspections/defects-table";
import { useInspection, useInspectionFrames, useInspectionMedia } from "@/lib/hooks/use-inspections";
import { useDefects } from "@/lib/hooks/use-defects";
import { useReport, getReportDownloadUrl } from "@/lib/hooks/use-reports";
import { useAsset } from "@/lib/hooks/use-assets";
import { INSPECTION_STATUS_COLOR, INSPECTION_STATUS_LABELS, MEDIA_TYPE_LABELS } from "@/lib/constants";
import { formatDateTime } from "@/lib/utils";

const PROCESSING_STATUSES = new Set(["pending", "uploading", "processing", "analyzing"]);
const STATUS_PROGRESS: Record<string, number> = { pending: 10, uploading: 25, processing: 55, analyzing: 80, completed: 100, failed: 100 };

export default function InspectionDetailPage() {
  const params = useParams<{ id: string }>();
  const { toast } = useToast();
  const queryClient = useQueryClient();
  const { data: inspection, error } = useInspection(params.id);
  const { data: asset } = useAsset(inspection?.asset_id);
  const { data: media } = useInspectionMedia(params.id);
  const { data: frames } = useInspectionFrames(params.id);
  const { data: defects } = useDefects({ inspection_id: params.id });
  const { data: report } = useReport(params.id);

  // Only the inspection itself is polled, so refresh its results whenever its status moves on.
  const status = inspection?.status;
  useEffect(() => {
    if (!status) return;
    queryClient.invalidateQueries({ queryKey: ["inspections", params.id, "frames"] });
    queryClient.invalidateQueries({ queryKey: ["inspections", params.id, "media"] });
    queryClient.invalidateQueries({ queryKey: ["defects"] });
    queryClient.invalidateQueries({ queryKey: ["reports", "inspection", params.id] });
  }, [status, params.id, queryClient]);

  if (error && !inspection) {
    return (
      <div>
        <Topbar title="Inspection" />
        <main className="p-6 text-sm text-muted-foreground">Could not load this inspection: {error.message}</main>
      </div>
    );
  }

  if (!inspection) {
    return (
      <div>
        <Topbar title="Inspection" />
        <main className="space-y-4 p-6">
          <Skeleton className="h-24" />
          <Skeleton className="h-96" />
        </main>
      </div>
    );
  }

  const isProcessing = PROCESSING_STATUSES.has(inspection.status);

  return (
    <div>
      <Topbar
        title={inspection.title}
        description={asset?.name}
        actions={
          report?.pdf_s3_key && (
            <Button
              size="sm"
              variant="outline"
              onClick={async () => {
                // Open the tab synchronously (within the click's user-gesture) so
                // popup blockers don't reject it once the URL fetch resolves later.
                const tab = window.open("", "_blank");
                try {
                  const url = await getReportDownloadUrl(report.id);
                  if (tab) tab.location.href = url;
                } catch (err) {
                  tab?.close();
                  toast({ title: "Download failed", description: err instanceof Error ? err.message : undefined, variant: "destructive" });
                }
              }}
            >
              <Download className="h-4 w-4" /> Download PDF Report
            </Button>
          )
        }
      />

      <main className="space-y-6 p-6">
        <Card>
          <CardContent className="space-y-3 p-5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-3">
                <Badge variant={INSPECTION_STATUS_COLOR[inspection.status] as never}>{INSPECTION_STATUS_LABELS[inspection.status]}</Badge>
                <span className="text-xs text-muted-foreground">Created {formatDateTime(inspection.created_at)}</span>
              </div>
              {inspection.overall_risk_score !== null && (
                <div className="text-right">
                  <p className="text-xs text-muted-foreground">Overall Risk Score</p>
                  <p className="text-xl font-semibold text-mono-tabular text-foreground">{inspection.overall_risk_score.toFixed(0)}</p>
                </div>
              )}
            </div>

            {isProcessing && (
              <div className="space-y-1.5 pt-1">
                <div className="flex items-center gap-2 text-xs text-muted-foreground">
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                  Sentinel&apos;s agent team is analyzing this inspection — this page updates automatically.
                </div>
                <Progress value={STATUS_PROGRESS[inspection.status] ?? 10} />
              </div>
            )}

            {inspection.status === "failed" && inspection.error_message && (
              <p className="rounded-md border border-destructive/30 bg-destructive/10 p-2 text-xs text-destructive">
                {inspection.error_message}
              </p>
            )}

            {inspection.summary?.executive_summary && (
              <p className="border-t border-border pt-3 text-sm text-foreground">{inspection.summary.executive_summary}</p>
            )}
          </CardContent>
        </Card>

        <Tabs defaultValue="frames">
          <TabsList>
            <TabsTrigger value="frames">Frame Explorer</TabsTrigger>
            <TabsTrigger value="defects">Defects ({defects?.length ?? 0})</TabsTrigger>
            <TabsTrigger value="media">Media ({media?.length ?? 0})</TabsTrigger>
          </TabsList>

          <TabsContent value="frames">
            <Card>
              <CardContent className="p-5">
                <FrameExplorer frames={frames ?? []} />
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="defects">
            <Card>
              <CardContent className="p-0">
                <DefectsTable defects={defects ?? []} />
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="media">
            <Card>
              <CardHeader>
                <CardTitle>Uploaded Media</CardTitle>
              </CardHeader>
              <CardContent className="space-y-2">
                {media?.map((m) => (
                  <div key={m.id} className="flex items-center justify-between rounded-md border border-border px-3 py-2 text-sm">
                    <div>
                      <p className="font-medium text-foreground">{m.original_filename}</p>
                      <p className="text-xs text-muted-foreground">
                        {MEDIA_TYPE_LABELS[m.media_type]} {m.duration_seconds ? `· ${m.duration_seconds.toFixed(0)}s` : ""} {m.source_device ? `· ${m.source_device}` : ""}
                      </p>
                    </div>
                    <Badge variant={m.status === "processed" ? "success" : m.status === "failed" ? "destructive" : "secondary"}>
                      {m.status}
                    </Badge>
                  </div>
                ))}
                {(!media || media.length === 0) && <p className="text-xs text-muted-foreground">No media uploaded.</p>}
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </main>
    </div>
  );
}
