"use client";

import { useMemo, useState } from "react";
import { ChevronLeft, ChevronRight, Flame, ScanEye, SquareDashedMousePointer } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";
import { DAMAGE_TYPE_LABELS } from "@/lib/constants";
import type { Frame } from "@/lib/types";

type ViewMode = "raw" | "annotated" | "heatmap";

export function FrameExplorer({ frames }: { frames: Frame[] }) {
  const [selectedIndex, setSelectedIndex] = useState(0);
  const [viewMode, setViewMode] = useState<ViewMode>("annotated");

  const sortedFrames = useMemo(() => [...frames].sort((a, b) => a.timestamp_seconds - b.timestamp_seconds), [frames]);
  const frame = sortedFrames[selectedIndex];

  if (!frame) {
    return <p className="p-6 text-center text-sm text-muted-foreground">No frames extracted yet.</p>;
  }

  const imageUrl =
    viewMode === "heatmap" && frame.heatmap_s3_key
      ? frame.heatmap_s3_key
      : viewMode === "annotated" && frame.annotated_s3_key
        ? frame.annotated_s3_key
        : frame.s3_key;

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2 text-xs text-muted-foreground">
          <span>
            Frame {selectedIndex + 1} of {sortedFrames.length}
          </span>
          <span>·</span>
          <span>t={frame.timestamp_seconds.toFixed(1)}s</span>
        </div>
        <div className="flex items-center gap-1 rounded-md bg-secondary p-1">
          <ViewModeButton icon={SquareDashedMousePointer} label="Raw" active={viewMode === "raw"} onClick={() => setViewMode("raw")} />
          <ViewModeButton icon={ScanEye} label="Annotated" active={viewMode === "annotated"} onClick={() => setViewMode("annotated")} />
          <ViewModeButton icon={Flame} label="Heatmap" active={viewMode === "heatmap"} onClick={() => setViewMode("heatmap")} disabled={!frame.heatmap_s3_key} />
        </div>
      </div>

      <div className="relative flex aspect-video items-center justify-center overflow-hidden rounded-lg border border-border bg-black">
        {imageUrl ? (
          // Presigned S3 URLs are one-off and dynamic — plain <img> avoids Next/Image's remote-loader constraints.
          // eslint-disable-next-line @next/next/no-img-element
          <img src={imageUrl} alt={`Frame ${frame.frame_index}`} className="max-h-full max-w-full object-contain" />
        ) : (
          <p className="text-sm text-muted-foreground">Image unavailable</p>
        )}

        <Button
          variant="secondary"
          size="icon"
          className="absolute left-3 top-1/2 -translate-y-1/2 opacity-80 hover:opacity-100"
          disabled={selectedIndex === 0}
          onClick={() => setSelectedIndex((i) => Math.max(0, i - 1))}
        >
          <ChevronLeft className="h-4 w-4" />
        </Button>
        <Button
          variant="secondary"
          size="icon"
          className="absolute right-3 top-1/2 -translate-y-1/2 opacity-80 hover:opacity-100"
          disabled={selectedIndex === sortedFrames.length - 1}
          onClick={() => setSelectedIndex((i) => Math.min(sortedFrames.length - 1, i + 1))}
        >
          <ChevronRight className="h-4 w-4" />
        </Button>
      </div>

      {frame.detections.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {frame.detections.map((d) => (
            <Badge key={d.id} variant="outline">
              {DAMAGE_TYPE_LABELS[d.damage_type]} · {(d.confidence * 100).toFixed(0)}%
            </Badge>
          ))}
        </div>
      )}

      <div className="flex gap-1.5 overflow-x-auto pb-1 scrollbar-thin">
        {sortedFrames.map((f, i) => (
          <button
            key={f.id}
            onClick={() => setSelectedIndex(i)}
            className={cn(
              "relative h-14 w-20 shrink-0 overflow-hidden rounded-md border-2 transition-colors",
              i === selectedIndex ? "border-primary" : "border-transparent opacity-70 hover:opacity-100"
            )}
          >
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={f.s3_key} alt="" className="h-full w-full object-cover" />
            {f.detections.length > 0 && <span className="absolute right-0.5 top-0.5 h-1.5 w-1.5 rounded-full bg-severity-high" />}
          </button>
        ))}
      </div>
    </div>
  );
}

function ViewModeButton({
  icon: Icon, label, active, onClick, disabled,
}: {
  icon: React.ComponentType<{ className?: string }>;
  label: string;
  active: boolean;
  onClick: () => void;
  disabled?: boolean;
}) {
  return (
    <button
      onClick={onClick}
      disabled={disabled}
      className={cn(
        "flex items-center gap-1.5 rounded-sm px-2.5 py-1 text-xs font-medium transition-colors disabled:pointer-events-none disabled:opacity-40",
        active ? "bg-background text-foreground shadow-sm" : "text-muted-foreground hover:text-foreground"
      )}
    >
      <Icon className="h-3.5 w-3.5" /> {label}
    </button>
  );
}
