"use client";

import { useCallback, useState } from "react";
import { CheckCircle2, FileVideo, Image as ImageIcon, Loader2, UploadCloud, XCircle } from "lucide-react";

import { cn } from "@/lib/utils";
import { uploadMediaFile } from "@/lib/hooks/use-inspections";
import type { MediaType } from "@/lib/types";

interface FileUploadState {
  file: File;
  mediaType: MediaType;
  progress: number;
  status: "pending" | "uploading" | "done" | "error";
  error?: string;
}

// What the analysis worker can decode. Checked by extension because browsers leave
// file.type empty for some formats, and dropped files bypass the input's accept filter.
const VIDEO_EXT = /\.(mp4|mov|m4v|avi|mkv|webm)$/i;
const IMAGE_EXT = /\.(jpe?g|png|webp|bmp|tiff?)$/i;

function inferMediaType(file: File): MediaType {
  if (VIDEO_EXT.test(file.name)) return "video";
  if (/360/i.test(file.name)) return "image_360";
  return "photo";
}

export function UploadDropzone({ inspectionId, onAllUploaded }: { inspectionId: string; onAllUploaded?: () => void }) {
  const [items, setItems] = useState<FileUploadState[]>([]);
  const [isDragging, setIsDragging] = useState(false);

  const startUploads = useCallback(
    (newItems: FileUploadState[]) => {
      newItems.forEach((item, idx) => {
        if (item.status === "error") return;
        const globalIndex = items.length + idx;
        setItems((prev) => prev.map((p, i) => (i === globalIndex ? { ...p, status: "uploading" } : p)));

        uploadMediaFile(inspectionId, item.file, item.mediaType, (pct) => {
          setItems((prev) => prev.map((p, i) => (i === globalIndex ? { ...p, progress: pct } : p)));
        })
          .then(() => {
            setItems((prev) => prev.map((p, i) => (i === globalIndex ? { ...p, status: "done", progress: 100 } : p)));
            onAllUploaded?.();
          })
          .catch((err) => {
            setItems((prev) =>
              prev.map((p, i) => (i === globalIndex ? { ...p, status: "error", error: err instanceof Error ? err.message : "Upload failed" } : p))
            );
          });
      });
    },
    [inspectionId, items.length, onAllUploaded]
  );

  function handleFiles(fileList: FileList | null) {
    if (!fileList || fileList.length === 0) return;
    const newItems: FileUploadState[] = Array.from(fileList).map((file) => {
      const supported = VIDEO_EXT.test(file.name) || IMAGE_EXT.test(file.name);
      return {
        file,
        mediaType: inferMediaType(file),
        progress: 0,
        status: supported ? "pending" : "error",
        error: supported ? undefined : "Unsupported file type",
      };
    });
    setItems((prev) => [...prev, ...newItems]);
    startUploads(newItems);
  }

  return (
    <div className="space-y-4">
      <label
        onDragOver={(e) => {
          e.preventDefault();
          setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setIsDragging(false);
          handleFiles(e.dataTransfer.files);
        }}
        className={cn(
          "flex cursor-pointer flex-col items-center justify-center gap-2 rounded-lg border-2 border-dashed border-border bg-secondary/20 px-6 py-12 text-center transition-colors",
          isDragging && "border-primary bg-primary/5"
        )}
      >
        <UploadCloud className="h-8 w-8 text-muted-foreground" />
        <p className="text-sm font-medium text-foreground">Drop drone footage, phone video, robot video, photos, or 360° images</p>
        <p className="text-xs text-muted-foreground">MP4, MOV, JPG, PNG — up to several GB per file</p>
        <input
          type="file"
          multiple
          accept="video/*,image/*"
          className="hidden"
          onChange={(e) => {
            handleFiles(e.target.files);
            e.target.value = ""; // so picking the same file again retries it
          }}
        />
      </label>

      {items.length > 0 && (
        <div className="space-y-2">
          {items.map((item, i) => (
            <div key={i} className="flex items-center gap-3 rounded-md border border-border px-3 py-2">
              {item.mediaType === "video" ? (
                <FileVideo className="h-4 w-4 shrink-0 text-muted-foreground" />
              ) : (
                <ImageIcon className="h-4 w-4 shrink-0 text-muted-foreground" />
              )}
              <div className="min-w-0 flex-1">
                <p className="truncate text-xs font-medium text-foreground">{item.file.name}</p>
                <div className="mt-1 h-1 w-full overflow-hidden rounded-full bg-secondary">
                  <div
                    className={cn("h-full rounded-full transition-all", item.status === "error" ? "bg-destructive" : "bg-primary")}
                    style={{ width: `${item.progress}%` }}
                  />
                </div>
                {item.error && <p className="mt-1 text-xs text-destructive">{item.error}</p>}
              </div>
              {item.status === "uploading" && <Loader2 className="h-4 w-4 shrink-0 animate-spin text-muted-foreground" />}
              {item.status === "done" && <CheckCircle2 className="h-4 w-4 shrink-0 text-severity-low" />}
              {item.status === "error" && <XCircle className="h-4 w-4 shrink-0 text-destructive" />}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
