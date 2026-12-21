"use client";

import { useState, type FormEvent } from "react";
import { CalendarClock, Loader2, Plus, Trash2 } from "lucide-react";

import { Topbar } from "@/components/layout/topbar";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import {
  Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle, DialogTrigger,
} from "@/components/ui/dialog";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { useToast } from "@/components/ui/toast";
import { useCreateScheduledInspection, useDeleteScheduledInspection, useScheduledInspections } from "@/lib/hooks/use-enterprise";
import { useAssets } from "@/lib/hooks/use-assets";
import { formatDateTime } from "@/lib/utils";

const CRON_PRESETS = [
  { label: "Daily at 8am", value: "0 8 * * *" },
  { label: "Weekly (Monday 8am)", value: "0 8 * * 1" },
  { label: "Monthly (1st, 8am)", value: "0 8 1 * *" },
  { label: "Quarterly (1st, 8am)", value: "0 8 1 */3 *" },
];

export default function ScheduledInspectionsPage() {
  const { toast } = useToast();
  const { data: scheduled } = useScheduledInspections();
  const { data: assets } = useAssets();
  const createScheduled = useCreateScheduledInspection();
  const deleteScheduled = useDeleteScheduledInspection();

  const [open, setOpen] = useState(false);
  const [assetId, setAssetId] = useState("");
  const [cron, setCron] = useState(CRON_PRESETS[2]!.value);
  const [notes, setNotes] = useState("");

  const assetById = new Map((assets ?? []).map((a) => [a.id, a]));

  async function onCreate(e: FormEvent) {
    e.preventDefault();
    try {
      await createScheduled.mutateAsync({ asset_id: assetId, cron_expression: cron, notes: notes || undefined });
      setOpen(false);
      setNotes("");
    } catch (err) {
      toast({ title: "Failed to create schedule", description: err instanceof Error ? err.message : undefined, variant: "destructive" });
    }
  }

  return (
    <div>
      <Topbar
        title="Scheduled Inspections"
        description="Automate recurring drone flyovers, walkdowns, and re-inspections"
        actions={
          <Dialog open={open} onOpenChange={setOpen}>
            <DialogTrigger asChild>
              <Button size="sm">
                <Plus className="h-4 w-4" /> New schedule
              </Button>
            </DialogTrigger>
            <DialogContent>
              <DialogHeader>
                <DialogTitle>Schedule a recurring inspection</DialogTitle>
              </DialogHeader>
              <form className="space-y-4" onSubmit={onCreate}>
                <div className="space-y-1.5">
                  <Label>Asset</Label>
                  <Select value={assetId} onValueChange={setAssetId}>
                    <SelectTrigger>
                      <SelectValue placeholder="Select an asset" />
                    </SelectTrigger>
                    <SelectContent>
                      {assets?.map((a) => (
                        <SelectItem key={a.id} value={a.id}>
                          {a.name}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                <div className="space-y-1.5">
                  <Label>Frequency</Label>
                  <Select value={cron} onValueChange={setCron}>
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {CRON_PRESETS.map((p) => (
                        <SelectItem key={p.value} value={p.value}>
                          {p.label}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="sched-notes">Notes (optional)</Label>
                  <Input id="sched-notes" value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="Coordinate with facilities team" />
                </div>
                <DialogFooter>
                  <Button type="submit" disabled={!assetId || createScheduled.isPending}>
                    {createScheduled.isPending && <Loader2 className="h-4 w-4 animate-spin" />}
                    Save schedule
                  </Button>
                </DialogFooter>
              </form>
            </DialogContent>
          </Dialog>
        }
      />

      <main className="p-6">
        <Card>
          <CardContent className="p-0">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Asset</TableHead>
                  <TableHead>Schedule</TableHead>
                  <TableHead>Next run</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead className="w-10" />
                </TableRow>
              </TableHeader>
              <TableBody>
                {scheduled?.map((s) => (
                  <TableRow key={s.id}>
                    <TableCell className="font-medium text-foreground">{assetById.get(s.asset_id)?.name ?? "—"}</TableCell>
                    <TableCell className="flex items-center gap-2 text-muted-foreground">
                      <CalendarClock className="h-3.5 w-3.5" />
                      <code className="text-xs">{s.cron_expression}</code>
                    </TableCell>
                    <TableCell className="text-muted-foreground">{s.next_run_at ? formatDateTime(s.next_run_at) : "—"}</TableCell>
                    <TableCell>
                      <Badge variant={s.is_active ? "success" : "secondary"}>{s.is_active ? "Active" : "Paused"}</Badge>
                    </TableCell>
                    <TableCell>
                      <button onClick={() => deleteScheduled.mutate(s.id, { onError: (err) => toast({ title: "Failed to delete schedule", description: err.message, variant: "destructive" }) })} className="text-muted-foreground hover:text-destructive">
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </TableCell>
                  </TableRow>
                ))}
                {(!scheduled || scheduled.length === 0) && (
                  <TableRow>
                    <TableCell colSpan={5} className="text-center text-muted-foreground">
                      No scheduled inspections yet.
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
