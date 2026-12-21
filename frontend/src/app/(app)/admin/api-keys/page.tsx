"use client";

import { useState, type FormEvent } from "react";
import { Copy, KeyRound, Loader2, Plus, Trash2 } from "lucide-react";

import { Topbar } from "@/components/layout/topbar";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import {
  Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle, DialogTrigger,
} from "@/components/ui/dialog";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { useApiKeys, useCreateApiKey, useRevokeApiKey } from "@/lib/hooks/use-enterprise";
import { formatDateTime } from "@/lib/utils";
import { useToast } from "@/components/ui/toast";

export default function ApiKeysPage() {
  const { data: keys } = useApiKeys();
  const createKey = useCreateApiKey();
  const revokeKey = useRevokeApiKey();
  const { toast } = useToast();

  const [open, setOpen] = useState(false);
  const [name, setName] = useState("");
  const [newKey, setNewKey] = useState<string | null>(null);

  async function onCreate(e: FormEvent) {
    e.preventDefault();
    try {
      const result = await createKey.mutateAsync(name);
      setNewKey(result.plaintext_key);
      setName("");
    } catch (err) {
      toast({ title: "Failed to create key", description: err instanceof Error ? err.message : undefined, variant: "destructive" });
    }
  }

  function closeDialog() {
    setOpen(false);
    setNewKey(null);
  }

  return (
    <div>
      <Topbar
        title="API Keys"
        description="Programmatic access to the Sentinel API for integrations and automation"
        actions={
          <Dialog open={open} onOpenChange={(v) => (v ? setOpen(true) : closeDialog())}>
            <DialogTrigger asChild>
              <Button size="sm">
                <Plus className="h-4 w-4" /> New API key
              </Button>
            </DialogTrigger>
            <DialogContent>
              <DialogHeader>
                <DialogTitle>{newKey ? "API key created" : "Create API key"}</DialogTitle>
              </DialogHeader>
              {newKey ? (
                <div className="space-y-3">
                  <p className="text-xs text-muted-foreground">
                    Copy this key now — for security, you won&apos;t be able to see it again.
                  </p>
                  <div className="flex items-center gap-2 rounded-md border border-border bg-secondary/40 p-3">
                    <code className="flex-1 truncate text-xs">{newKey}</code>
                    <button onClick={() => { navigator.clipboard.writeText(newKey); toast({ title: "Copied to clipboard" }); }}>
                      <Copy className="h-4 w-4 text-muted-foreground hover:text-foreground" />
                    </button>
                  </div>
                  <Button className="w-full" onClick={closeDialog}>
                    Done
                  </Button>
                </div>
              ) : (
                <form className="space-y-4" onSubmit={onCreate}>
                  <div className="space-y-1.5">
                    <Label htmlFor="key-name">Key name</Label>
                    <Input id="key-name" required value={name} onChange={(e) => setName(e.target.value)} placeholder="CI pipeline integration" />
                  </div>
                  <DialogFooter>
                    <Button type="submit" disabled={createKey.isPending}>
                      {createKey.isPending && <Loader2 className="h-4 w-4 animate-spin" />}
                      Create key
                    </Button>
                  </DialogFooter>
                </form>
              )}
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
                  <TableHead>Name</TableHead>
                  <TableHead>Prefix</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>Last used</TableHead>
                  <TableHead className="w-10" />
                </TableRow>
              </TableHeader>
              <TableBody>
                {keys?.map((k) => (
                  <TableRow key={k.id}>
                    <TableCell className="flex items-center gap-2 font-medium text-foreground">
                      <KeyRound className="h-3.5 w-3.5 text-muted-foreground" /> {k.name}
                    </TableCell>
                    <TableCell className="text-mono-tabular text-muted-foreground">{k.prefix}…</TableCell>
                    <TableCell>
                      <Badge variant={k.is_active ? "success" : "destructive"}>{k.is_active ? "Active" : "Revoked"}</Badge>
                    </TableCell>
                    <TableCell className="text-muted-foreground">{k.last_used_at ? formatDateTime(k.last_used_at) : "Never"}</TableCell>
                    <TableCell>
                      {k.is_active && (
                        <button onClick={() => revokeKey.mutate(k.id, { onError: (err) => toast({ title: "Failed to revoke key", description: err.message, variant: "destructive" }) })} className="text-muted-foreground hover:text-destructive">
                          <Trash2 className="h-4 w-4" />
                        </button>
                      )}
                    </TableCell>
                  </TableRow>
                ))}
                {(!keys || keys.length === 0) && (
                  <TableRow>
                    <TableCell colSpan={5} className="text-center text-muted-foreground">
                      No API keys yet.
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
