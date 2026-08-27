"use client";

import { useState, type FormEvent } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { ArrowRight, Loader2 } from "lucide-react";

import { Topbar } from "@/components/layout/topbar";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { UploadDropzone } from "@/components/inspections/upload-dropzone";
import { useAssets } from "@/lib/hooks/use-assets";
import { useCreateInspection } from "@/lib/hooks/use-inspections";
import { useToast } from "@/components/ui/toast";
import type { Inspection } from "@/lib/types";

export default function NewInspectionPage() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { data: assets } = useAssets();
  const createInspection = useCreateInspection();
  const { toast } = useToast();

  const [assetId, setAssetId] = useState(searchParams.get("asset_id") ?? "");
  const [title, setTitle] = useState("");
  const [inspection, setInspection] = useState<Inspection | null>(null);
  const [uploadedCount, setUploadedCount] = useState(0);

  async function onCreate(e: FormEvent) {
    e.preventDefault();
    try {
      const created = await createInspection.mutateAsync({ asset_id: assetId, title });
      setInspection(created);
    } catch (err) {
      toast({ title: "Failed to create inspection", description: err instanceof Error ? err.message : undefined, variant: "destructive" });
    }
  }

  return (
    <div>
      <Topbar title="New Inspection" description="Upload footage for automated AI visual inspection" />

      <main className="mx-auto max-w-2xl space-y-6 p-6">
        <Card>
          <CardHeader>
            <CardTitle>1. Inspection details</CardTitle>
          </CardHeader>
          <CardContent>
            <form className="space-y-4" onSubmit={onCreate}>
              <div className="space-y-1.5">
                <Label>Asset</Label>
                <Select value={assetId} onValueChange={setAssetId} disabled={!!inspection}>
                  <SelectTrigger>
                    <SelectValue placeholder="Select an asset" />
                  </SelectTrigger>
                  <SelectContent>
                    {assets?.map((asset) => (
                      <SelectItem key={asset.id} value={asset.id}>
                        {asset.name}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="title">Inspection title</Label>
                <Input
                  id="title"
                  required
                  disabled={!!inspection}
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="Q3 2026 Drone Survey"
                />
              </div>
              {!inspection && (
                <Button type="submit" disabled={!assetId || createInspection.isPending}>
                  {createInspection.isPending && <Loader2 className="h-4 w-4 animate-spin" />}
                  Create & continue to upload
                </Button>
              )}
            </form>
          </CardContent>
        </Card>

        {inspection && (
          <Card>
            <CardHeader>
              <CardTitle>2. Upload media</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <UploadDropzone inspectionId={inspection.id} onAllUploaded={() => setUploadedCount((c) => c + 1)} />
              <Button className="w-full" onClick={() => router.push(`/inspections/${inspection.id}`)} disabled={uploadedCount === 0}>
                View inspection & analysis progress <ArrowRight className="h-4 w-4" />
              </Button>
            </CardContent>
          </Card>
        )}
      </main>
    </div>
  );
}
