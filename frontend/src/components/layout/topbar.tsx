"use client";

import Link from "next/link";
import { Bell, LogOut, UserCircle } from "lucide-react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import type { ReactNode } from "react";

import { api } from "@/lib/api";
import { useAuth, ROLE_LABELS } from "@/lib/auth-context";
import { initials } from "@/lib/utils";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import {
  DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuLabel,
  DropdownMenuSeparator, DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import type { NotificationItem } from "@/lib/types";

export function Topbar({ title, description, actions }: { title: string; description?: string; actions?: ReactNode }) {
  const { user, logout } = useAuth();

  const { data: notifications } = useQuery({
    queryKey: ["notifications", "unread"],
    queryFn: () => api.get<NotificationItem[]>("/notifications?unread_only=true"),
    enabled: !!user,
    refetchInterval: 30_000,
  });

  const queryClient = useQueryClient();
  const markRead = useMutation({
    mutationFn: (id: string) => api.patch(`/notifications/${id}/read`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["notifications"] }),
  });

  const unreadCount = notifications?.length ?? 0;

  return (
    <header className="sticky top-0 z-20 flex h-14 items-center justify-between border-b border-border bg-background/90 px-6 backdrop-blur">
      <div>
        <h1 className="text-sm font-semibold text-foreground">{title}</h1>
        {description && <p className="text-xs text-muted-foreground">{description}</p>}
      </div>

      <div className="flex items-center gap-3">
        {actions}

        <DropdownMenu>
          <DropdownMenuTrigger className="relative flex h-8 w-8 items-center justify-center rounded-md text-muted-foreground hover:bg-secondary hover:text-foreground">
            <Bell className="h-4 w-4" />
            {unreadCount > 0 && (
              <span className="absolute -right-0.5 -top-0.5 flex h-4 w-4 items-center justify-center rounded-full bg-primary text-[9px] font-bold text-primary-foreground">
                {unreadCount > 9 ? "9+" : unreadCount}
              </span>
            )}
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end" className="w-80">
            <DropdownMenuLabel>Notifications</DropdownMenuLabel>
            <DropdownMenuSeparator />
            {!notifications || notifications.length === 0 ? (
              <p className="px-2 py-4 text-center text-xs text-muted-foreground">You&apos;re all caught up.</p>
            ) : (
              <div className="max-h-80 space-y-0.5 overflow-y-auto scrollbar-thin">
                {notifications.map((n) => (
                  <Link
                    key={n.id}
                    href={n.link ?? "#"}
                    onClick={() => markRead.mutate(n.id)}
                    className="block rounded-sm px-2 py-2 hover:bg-secondary"
                  >
                    <p className="text-xs font-medium text-foreground">{n.title}</p>
                    {n.body && <p className="mt-0.5 line-clamp-2 text-xs text-muted-foreground">{n.body}</p>}
                  </Link>
                ))}
              </div>
            )}
          </DropdownMenuContent>
        </DropdownMenu>

        <DropdownMenu>
          <DropdownMenuTrigger className="flex items-center gap-2 rounded-md px-1.5 py-1 hover:bg-secondary">
            <Avatar className="h-7 w-7">
              <AvatarFallback>{user ? initials(user.full_name) : <UserCircle className="h-4 w-4" />}</AvatarFallback>
            </Avatar>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end" className="w-56">
            <DropdownMenuLabel className="flex flex-col gap-0.5">
              <span className="text-sm font-medium text-foreground">{user?.full_name}</span>
              <span className="text-xs text-muted-foreground">{user?.email}</span>
            </DropdownMenuLabel>
            <DropdownMenuSeparator />
            {user && <Badge variant="outline" className="mx-2 mb-1 w-fit">{ROLE_LABELS[user.role]}</Badge>}
            <DropdownMenuSeparator />
            <DropdownMenuItem onClick={logout} className="text-destructive">
              <LogOut className="mr-2 h-4 w-4" /> Sign out
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </div>
    </header>
  );
}
