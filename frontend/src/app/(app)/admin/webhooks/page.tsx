"use client";

import { useState, type FormEvent } from "react";
import { Loader2, Plus, Trash2, Webhook as WebhookIcon } from "lucide-react";

import { Topbar } from "@/components/layout/topbar";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import { Checkbox } from "@/components/ui/checkbox";
import {
  Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle, DialogTrigger,
} from "@/components/ui/dialog";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { useToast } from "@/components/ui/toast";
import { useCreateWebhook, useDeleteWebhook, useWebhooks } from "@/lib/hooks/use-enterprise";

const EVENT_TYPES = ["inspection.completed", "defect.critical", "report.ready", "asset.created"];

export default function WebhooksPage() {
  const { toast } = useToast();
  const { data: webhooks } = useWebhooks();
  const createWebhook = useCreateWebhook();
  const deleteWebhook = useDeleteWebhook();

  const [open, setOpen] = useState(false);
  const [url, setUrl] = useState("");
  const [events, setEvents] = useState<string[]>(["inspection.completed"]);

  async function onCreate(e: FormEvent) {
    e.preventDefault();
    try {
      await createWebhook.mutateAsync({ url, event_types: events });
      setOpen(false);
      setUrl("");
    } catch (err) {
      toast({ title: "Failed to create webhook", description: err instanceof Error ? err.message : undefined, variant: "destructive" });
    }
  }

  return (
    <div>
      <Topbar
        title="Webhooks"
        description="Notify external systems the moment an inspection completes or a critical defect is found"
        actions={
          <Dialog open={open} onOpenChange={setOpen}>
            <DialogTrigger asChild>
              <Button size="sm">
                <Plus className="h-4 w-4" /> New webhook
              </Button>
            </DialogTrigger>
            <DialogContent>
              <DialogHeader>
                <DialogTitle>Create webhook endpoint</DialogTitle>
              </DialogHeader>
              <form className="space-y-4" onSubmit={onCreate}>
                <div className="space-y-1.5">
                  <Label htmlFor="webhook-url">Endpoint URL</Label>
                  <Input id="webhook-url" type="url" required value={url} onChange={(e) => setUrl(e.target.value)} placeholder="https://yourapp.com/webhooks/sentinel" />
                </div>
                <div className="space-y-2">
                  <Label>Events</Label>
                  {EVENT_TYPES.map((evt) => (
                    <label key={evt} className="flex items-center gap-2 text-sm">
                      <Checkbox
                        checked={events.includes(evt)}
                        onCheckedChange={(checked) =>
                          setEvents((prev) => (checked ? [...prev, evt] : prev.filter((e) => e !== evt)))
                        }
                      />
                      <code className="text-xs">{evt}</code>
                    </label>
                  ))}
                </div>
                <DialogFooter>
                  <Button type="submit" disabled={createWebhook.isPending || events.length === 0}>
                    {createWebhook.isPending && <Loader2 className="h-4 w-4 animate-spin" />}
                    Create webhook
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
                  <TableHead>Endpoint</TableHead>
                  <TableHead>Events</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead className="w-10" />
                </TableRow>
              </TableHeader>
              <TableBody>
                {webhooks?.map((w) => (
                  <TableRow key={w.id}>
                    <TableCell className="flex items-center gap-2 font-medium text-foreground">
                      <WebhookIcon className="h-3.5 w-3.5 text-muted-foreground" />
                      <span className="truncate">{w.url}</span>
                    </TableCell>
                    <TableCell>
                      <div className="flex flex-wrap gap-1">
                        {w.event_types.map((e) => (
                          <Badge key={e} variant="outline">
                            {e}
                          </Badge>
                        ))}
                      </div>
                    </TableCell>
                    <TableCell>
                      <Badge variant={w.is_active ? "success" : "destructive"}>{w.is_active ? "Active" : "Disabled"}</Badge>
                    </TableCell>
                    <TableCell>
                      <button onClick={() => deleteWebhook.mutate(w.id, { onError: (err) => toast({ title: "Failed to delete webhook", description: err.message, variant: "destructive" }) })} className="text-muted-foreground hover:text-destructive">
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </TableCell>
                  </TableRow>
                ))}
                {(!webhooks || webhooks.length === 0) && (
                  <TableRow>
                    <TableCell colSpan={4} className="text-center text-muted-foreground">
                      No webhooks configured.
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
