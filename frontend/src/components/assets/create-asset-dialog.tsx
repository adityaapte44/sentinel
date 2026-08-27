"use client";

import { useState, type FormEvent } from "react";
import { Loader2, Plus } from "lucide-react";

import { Button } from "@/components/ui/button";
import {
  Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle, DialogTrigger,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { useCreateAsset } from "@/lib/hooks/use-assets";
import { ASSET_TYPE_LABELS } from "@/lib/constants";
import type { AssetType } from "@/lib/types";
import { useToast } from "@/components/ui/toast";

export function CreateAssetDialog() {
  const [open, setOpen] = useState(false);
  const [name, setName] = useState("");
  const [assetType, setAssetType] = useState<AssetType>("bridge");
  const [address, setAddress] = useState("");
  const createAsset = useCreateAsset();
  const { toast } = useToast();

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    try {
      await createAsset.mutateAsync({ name, asset_type: assetType, address: address || undefined });
      toast({ title: "Asset created", description: name, variant: "success" });
      setOpen(false);
      setName("");
      setAddress("");
    } catch (err) {
      toast({ title: "Failed to create asset", description: err instanceof Error ? err.message : undefined, variant: "destructive" });
    }
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button size="sm">
          <Plus className="h-4 w-4" /> New Asset
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Register a new asset</DialogTitle>
        </DialogHeader>
        <form className="space-y-4" onSubmit={onSubmit}>
          <div className="space-y-1.5">
            <Label htmlFor="asset-name">Asset name</Label>
            <Input id="asset-name" required value={name} onChange={(e) => setName(e.target.value)} placeholder="Route 9 Overpass Bridge" />
          </div>
          <div className="space-y-1.5">
            <Label>Asset type</Label>
            <Select value={assetType} onValueChange={(v) => setAssetType(v as AssetType)}>
              <SelectTrigger>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {Object.entries(ASSET_TYPE_LABELS).map(([value, label]) => (
                  <SelectItem key={value} value={value}>
                    {label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="asset-address">Address / location (optional)</Label>
            <Input id="asset-address" value={address} onChange={(e) => setAddress(e.target.value)} placeholder="123 Main St, Springfield" />
          </div>
          <DialogFooter>
            <Button type="submit" disabled={createAsset.isPending}>
              {createAsset.isPending && <Loader2 className="h-4 w-4 animate-spin" />}
              Create asset
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
