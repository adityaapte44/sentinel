"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard, Boxes, ClipboardList, Search, BookOpenText, Users,
  ScrollText, KeyRound, Webhook, CalendarClock, Settings,
} from "lucide-react";

import { cn } from "@/lib/utils";
import { useAuth, hasMinRole } from "@/lib/auth-context";
import { SentinelWordmark } from "@/components/layout/logo";

interface NavItem {
  href: string;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
  minRole?: string;
}

const PRIMARY_NAV: NavItem[] = [
  { href: "/dashboard", label: "Overview", icon: LayoutDashboard },
  { href: "/assets", label: "Assets", icon: Boxes },
  { href: "/inspections", label: "Inspections", icon: ClipboardList },
  { href: "/search", label: "Search", icon: Search },
  { href: "/knowledge-base", label: "Knowledge Base", icon: BookOpenText },
];

const ADMIN_NAV: NavItem[] = [
  { href: "/admin/users", label: "Users & Roles", icon: Users, minRole: "administrator" },
  { href: "/settings", label: "Scheduled Inspections", icon: CalendarClock, minRole: "manager" },
  { href: "/admin/audit-log", label: "Audit Log", icon: ScrollText, minRole: "manager" },
  { href: "/admin/api-keys", label: "API Keys", icon: KeyRound, minRole: "administrator" },
  { href: "/admin/webhooks", label: "Webhooks", icon: Webhook, minRole: "administrator" },
];

function NavLink({ item }: { item: NavItem }) {
  const pathname = usePathname();
  const active = pathname === item.href || pathname?.startsWith(item.href + "/");
  const Icon = item.icon;
  return (
    <Link
      href={item.href}
      className={cn(
        "flex items-center gap-2.5 rounded-md px-3 py-2 text-sm font-medium transition-colors",
        active ? "bg-primary/12 text-primary" : "text-muted-foreground hover:bg-secondary hover:text-foreground"
      )}
    >
      <Icon className="h-4 w-4 shrink-0" />
      <span className="truncate">{item.label}</span>
    </Link>
  );
}

export function Sidebar() {
  const { user } = useAuth();

  return (
    <aside className="fixed inset-y-0 left-0 z-30 hidden w-60 flex-col border-r border-border bg-card md:flex">
      <div className="flex h-14 items-center border-b border-border px-4">
        <SentinelWordmark />
      </div>

      <nav className="flex-1 space-y-6 overflow-y-auto px-3 py-4 scrollbar-thin">
        <div className="space-y-1">
          {PRIMARY_NAV.map((item) => (
            <NavLink key={item.href} item={item} />
          ))}
        </div>

        {user && ADMIN_NAV.some((i) => !i.minRole || hasMinRole(user, i.minRole)) && (
          <div>
            <p className="px-3 pb-1 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground/70">
              Administration
            </p>
            <div className="space-y-1">
              {ADMIN_NAV.filter((i) => !i.minRole || hasMinRole(user, i.minRole)).map((item) => (
                <NavLink key={item.href} item={item} />
              ))}
            </div>
          </div>
        )}
      </nav>

      <div className="border-t border-border p-3">
        <div className="flex items-center gap-2 rounded-md px-2 py-1.5 text-xs text-muted-foreground">
          <Settings className="h-3.5 w-3.5" />
          <span>Sentinel v0.1.0 · Enterprise</span>
        </div>
      </div>
    </aside>
  );
}
