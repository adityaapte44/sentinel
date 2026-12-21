"use client";

import { useRef, useState, type FormEvent } from "react";
import { FileText, Loader2, Send, Trash2, Upload } from "lucide-react";

import { Topbar } from "@/components/layout/topbar";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { useDeleteDocument, useDocuments, useRagQuery, useUploadDocument } from "@/lib/hooks/use-documents";
import { DOCUMENT_TYPE_LABELS } from "@/lib/constants";
import type { DocumentType } from "@/lib/types";
import { useToast } from "@/components/ui/toast";

export default function KnowledgeBasePage() {
  const { data: documents } = useDocuments();
  const uploadDocument = useUploadDocument();
  const deleteDocument = useDeleteDocument();
  const ragQuery = useRagQuery();
  const { toast } = useToast();

  const [docType, setDocType] = useState<DocumentType>("inspection_standard");
  const [question, setQuestion] = useState("");
  const [conversation, setConversation] = useState<{ question: string; answer: string; citations: { document_title: string; excerpt: string }[] }[]>([]);
  const fileInputRef = useRef<HTMLInputElement>(null);

  async function handleFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    try {
      await uploadDocument.mutateAsync({ file, docType });
      toast({ title: "Document uploaded", description: `${file.name} is being indexed`, variant: "success" });
    } catch (err) {
      toast({ title: "Upload failed", description: err instanceof Error ? err.message : undefined, variant: "destructive" });
    } finally {
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  }

  async function onAsk(e: FormEvent) {
    e.preventDefault();
    if (!question.trim()) return;
    const q = question;
    setQuestion("");
    try {
      const result = await ragQuery.mutateAsync(q);
      setConversation((prev) => [...prev, { question: q, answer: result.answer, citations: result.citations }]);
    } catch (err) {
      toast({ title: "Query failed", description: err instanceof Error ? err.message : undefined, variant: "destructive" });
    }
  }

  return (
    <div>
      <Topbar title="Knowledge Base" description="Engineering manuals, inspection standards, OSHA, ASTM, codes — ask questions grounded in your own documentation" />

      <main className="grid grid-cols-1 gap-6 p-6 lg:grid-cols-3">
        <Card className="lg:col-span-1">
          <CardHeader>
            <CardTitle>Reference Documents</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <Select value={docType} onValueChange={(v) => setDocType(v as DocumentType)}>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {Object.entries(DOCUMENT_TYPE_LABELS).map(([value, label]) => (
                    <SelectItem key={value} value={value}>
                      {label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <Button variant="outline" className="w-full" onClick={() => fileInputRef.current?.click()} disabled={uploadDocument.isPending}>
                {uploadDocument.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Upload className="h-4 w-4" />}
                Upload document
              </Button>
              <input ref={fileInputRef} type="file" accept=".pdf,.txt,.md" className="hidden" onChange={handleFileChange} />
            </div>

            <div className="space-y-2">
              {documents?.map((doc) => (
                <div key={doc.id} className="flex items-center justify-between gap-2 rounded-md border border-border px-3 py-2">
                  <div className="flex min-w-0 items-center gap-2">
                    <FileText className="h-4 w-4 shrink-0 text-muted-foreground" />
                    <div className="min-w-0">
                      <p className="truncate text-xs font-medium text-foreground">{doc.title}</p>
                      <p className="text-[11px] text-muted-foreground">{DOCUMENT_TYPE_LABELS[doc.doc_type]}</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge variant={doc.status === "indexed" ? "success" : doc.status === "failed" ? "destructive" : "secondary"}>
                      {doc.status}
                    </Badge>
                    <button onClick={() => deleteDocument.mutate(doc.id, { onError: (err) => toast({ title: "Failed to delete document", description: err.message, variant: "destructive" }) })} className="text-muted-foreground hover:text-destructive">
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>
              ))}
              {(!documents || documents.length === 0) && (
                <p className="text-xs text-muted-foreground">No documents uploaded yet.</p>
              )}
            </div>
          </CardContent>
        </Card>

        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>Ask Sentinel</CardTitle>
          </CardHeader>
          <CardContent className="flex h-[560px] flex-col">
            <div className="flex-1 space-y-4 overflow-y-auto pr-1 scrollbar-thin">
              {conversation.length === 0 && (
                <p className="rounded-md border border-dashed border-border p-4 text-center text-xs text-muted-foreground">
                  Ask a question like &ldquo;What is the maximum allowable crack width per ACI 318 before repair is required?&rdquo;
                </p>
              )}
              {conversation.map((turn, i) => (
                <div key={i} className="space-y-2">
                  <p className="ml-auto w-fit max-w-[85%] rounded-lg rounded-tr-sm bg-primary/15 px-3 py-2 text-sm text-foreground">
                    {turn.question}
                  </p>
                  <div className="w-fit max-w-[85%] space-y-2 rounded-lg rounded-tl-sm border border-border bg-secondary/30 px-3 py-2">
                    <p className="text-sm text-foreground">{turn.answer}</p>
                    {turn.citations.length > 0 && (
                      <div className="space-y-1 border-t border-border pt-2">
                        {turn.citations.map((c, ci) => (
                          <p key={ci} className="text-[11px] text-muted-foreground">
                            <span className="font-medium text-foreground/80">[{ci + 1}] {c.document_title}</span> — {c.excerpt.slice(0, 140)}…
                          </p>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              ))}
              {ragQuery.isPending && <Loader2 className="h-4 w-4 animate-spin text-muted-foreground" />}
            </div>
            <form onSubmit={onAsk} className="mt-4 flex gap-2 border-t border-border pt-4">
              <Input value={question} onChange={(e) => setQuestion(e.target.value)} placeholder="Ask about a standard, code, or procedure..." />
              <Button type="submit" size="icon" disabled={ragQuery.isPending}>
                <Send className="h-4 w-4" />
              </Button>
            </form>
          </CardContent>
        </Card>
      </main>
    </div>
  );
}
