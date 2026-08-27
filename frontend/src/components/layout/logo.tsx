import { cn } from "@/lib/utils";

export function SentinelMark({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg" className={cn("h-5 w-5", className)}>
      <path
        d="M16 2L28 7V15C28 22.5 23 27.5 16 30C9 27.5 4 22.5 4 15V7L16 2Z"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinejoin="round"
        className="text-primary"
      />
      <circle cx="16" cy="15" r="4.5" stroke="currentColor" strokeWidth="1.75" className="text-primary" />
      <circle cx="16" cy="15" r="1.4" fill="currentColor" className="text-primary" />
    </svg>
  );
}

export function SentinelWordmark({ className }: { className?: string }) {
  return (
    <div className={cn("flex items-center gap-2", className)}>
      <SentinelMark />
      <span className="text-sm font-semibold tracking-[0.2em] text-foreground">SENTINEL</span>
    </div>
  );
}
