"use client";

import { useState, type FormEvent } from "react";
import { Loader2, Plus } from "lucide-react";

import { Topbar } from "@/components/layout/topbar";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import {
  Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle, DialogTrigger,
} from "@/components/ui/dialog";
import {
  DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { useInviteUser, useUpdateUserRole, useUsers } from "@/lib/hooks/use-enterprise";
import { ROLE_LABELS, useAuth } from "@/lib/auth-context";
import type { UserRole } from "@/lib/types";
import { useToast } from "@/components/ui/toast";

export default function UsersPage() {
  const { data: users } = useUsers();
  const { user: currentUser } = useAuth();
  const inviteUser = useInviteUser();
  const updateRole = useUpdateUserRole();
  const { toast } = useToast();

  const [open, setOpen] = useState(false);
  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState<UserRole>("inspector");

  async function onInvite(e: FormEvent) {
    e.preventDefault();
    try {
      await inviteUser.mutateAsync({ email, full_name: fullName, password, role });
      toast({ title: "User invited", description: email, variant: "success" });
      setOpen(false);
      setEmail("");
      setFullName("");
      setPassword("");
    } catch (err) {
      toast({ title: "Failed to invite user", description: err instanceof Error ? err.message : undefined, variant: "destructive" });
    }
  }

  return (
    <div>
      <Topbar
        title="Users & Roles"
        description="Manage who has access to Sentinel and what they can do"
        actions={
          <Dialog open={open} onOpenChange={setOpen}>
            <DialogTrigger asChild>
              <Button size="sm">
                <Plus className="h-4 w-4" /> Invite user
              </Button>
            </DialogTrigger>
            <DialogContent>
              <DialogHeader>
                <DialogTitle>Invite a team member</DialogTitle>
              </DialogHeader>
              <form className="space-y-4" onSubmit={onInvite}>
                <div className="space-y-1.5">
                  <Label htmlFor="invite-name">Full name</Label>
                  <Input id="invite-name" required value={fullName} onChange={(e) => setFullName(e.target.value)} />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="invite-email">Email</Label>
                  <Input id="invite-email" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="invite-password">Temporary password</Label>
                  <Input id="invite-password" type="password" required minLength={8} value={password} onChange={(e) => setPassword(e.target.value)} />
                </div>
                <div className="space-y-1.5">
                  <Label>Role</Label>
                  <Select value={role} onValueChange={(v) => setRole(v as UserRole)}>
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {Object.entries(ROLE_LABELS).map(([value, label]) => (
                        <SelectItem key={value} value={value}>
                          {label}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                <DialogFooter>
                  <Button type="submit" disabled={inviteUser.isPending}>
                    {inviteUser.isPending && <Loader2 className="h-4 w-4 animate-spin" />}
                    Send invite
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
                  <TableHead>Name</TableHead>
                  <TableHead>Email</TableHead>
                  <TableHead>Role</TableHead>
                  <TableHead>Status</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {users?.map((u) => (
                  <TableRow key={u.id}>
                    <TableCell className="font-medium text-foreground">{u.full_name}</TableCell>
                    <TableCell className="text-muted-foreground">{u.email}</TableCell>
                    <TableCell>
                      <DropdownMenu>
                        <DropdownMenuTrigger disabled={u.id === currentUser?.id}>
                          <Badge variant="outline" className="cursor-pointer">
                            {ROLE_LABELS[u.role]}
                          </Badge>
                        </DropdownMenuTrigger>
                        <DropdownMenuContent>
                          {Object.entries(ROLE_LABELS).map(([value, label]) => (
                            <DropdownMenuItem key={value} onClick={() => updateRole.mutate({ userId: u.id, role: value as UserRole }, { onError: (err) => toast({ title: "Failed to change role", description: err.message, variant: "destructive" }) })}>
                              {label}
                            </DropdownMenuItem>
                          ))}
                        </DropdownMenuContent>
                      </DropdownMenu>
                    </TableCell>
                    <TableCell>
                      <Badge variant={u.is_active ? "success" : "destructive"}>{u.is_active ? "Active" : "Disabled"}</Badge>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </CardContent>
        </Card>
      </main>
    </div>
  );
}
