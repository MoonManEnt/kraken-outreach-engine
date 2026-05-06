"use client";

import { useEffect, useRef, useState } from "react";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Input } from "@/components/ui/input";
import {
  fetchOutbound,
  approveMessage,
  rejectMessage,
  editMessage,
  triggerOutreach,
} from "@/lib/api-client";

type OutboundMessage = {
  id: string;
  prospect_company_name: string;
  prospect_contact_name: string;
  prospect_contact_email: string | null;
  subject: string | null;
  body: string;
  status: string;
  sequence_step: number | null;
  created_at: string;
};

export default function OutreachPage() {
  const [messages, setMessages] = useState<OutboundMessage[]>([]);
  const [loading, setLoading] = useState(true);
  const [editing, setEditing] = useState<Record<string, { subject: string; body: string }>>({});
  const [busy, setBusy] = useState<Record<string, boolean>>({});
  const [generating, setGenerating] = useState(false);
  const generateTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const load = async () => {
    setLoading(true);
    try {
      const data = await fetchOutbound("pending_approval");
      setMessages(data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    return () => {
      if (generateTimerRef.current) clearTimeout(generateTimerRef.current);
    };
  }, []);

  const startEdit = (msg: OutboundMessage) =>
    setEditing((prev) => ({
      ...prev,
      [msg.id]: { subject: msg.subject ?? "", body: msg.body },
    }));

  const cancelEdit = (id: string) =>
    setEditing((prev) => { const n = { ...prev }; delete n[id]; return n; });

  const saveEdit = async (id: string) => {
    const draft = editing[id];
    if (!draft) return;
    setBusy((b) => ({ ...b, [id]: true }));
    try {
      await editMessage(id, draft.subject, draft.body);
      cancelEdit(id);
      await load();
    } finally {
      setBusy((b) => ({ ...b, [id]: false }));
    }
  };

  const handleApprove = async (id: string) => {
    setBusy((b) => ({ ...b, [id]: true }));
    try {
      await approveMessage(id);
      setMessages((prev) => prev.filter((m) => m.id !== id));
    } finally {
      setBusy((b) => ({ ...b, [id]: false }));
    }
  };

  const handleReject = async (id: string) => {
    const reason = window.prompt("Rejection reason (optional):") ?? undefined;
    setBusy((b) => ({ ...b, [id]: true }));
    try {
      await rejectMessage(id, reason);
      setMessages((prev) => prev.filter((m) => m.id !== id));
    } finally {
      setBusy((b) => ({ ...b, [id]: false }));
    }
  };

  const handleGenerate = async () => {
    setGenerating(true);
    try {
      await triggerOutreach(20);
      generateTimerRef.current = setTimeout(load, 3000);
    } finally {
      setGenerating(false);
    }
  };

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold">Approval Queue</h1>
          <p className="text-sm text-zinc-400 mt-1">
            Review and approve first-touch emails before sending.
          </p>
        </div>
        <div className="flex gap-2">
          <Button size="sm" onClick={handleGenerate} disabled={generating}>
            {generating ? "Generating…" : "Generate Emails"}
          </Button>
          <Button size="sm" variant="ghost" onClick={load}>
            Refresh
          </Button>
        </div>
      </div>

      {loading ? (
        <p className="text-zinc-400">Loading…</p>
      ) : messages.length === 0 ? (
        <p className="text-zinc-500">
          No messages pending approval. Click &quot;Generate Emails&quot; to queue a batch.
        </p>
      ) : (
        <div className="space-y-4">
          {messages.map((msg) => {
            const draft = editing[msg.id];
            const isBusy = busy[msg.id] ?? false;
            return (
              <Card key={msg.id} className="bg-zinc-900 border-zinc-800">
                <CardHeader className="pb-2 flex flex-row items-start justify-between gap-4">
                  <div>
                    <p className="font-semibold text-white">{msg.prospect_company_name}</p>
                    <p className="text-sm text-zinc-400">
                      {msg.prospect_contact_name} &middot;{" "}
                      {msg.prospect_contact_email ?? "no email"}
                    </p>
                  </div>
                  <Badge variant="outline" className="text-xs shrink-0">
                    step {msg.sequence_step ?? 1}
                  </Badge>
                </CardHeader>
                <CardContent className="space-y-3">
                  {draft ? (
                    <>
                      <Input
                        className="bg-zinc-800 border-zinc-700 text-sm"
                        value={draft.subject}
                        onChange={(e) =>
                          setEditing((prev) => ({
                            ...prev,
                            [msg.id]: { ...prev[msg.id], subject: e.target.value },
                          }))
                        }
                        placeholder="Subject"
                      />
                      <Textarea
                        className="bg-zinc-800 border-zinc-700 text-sm min-h-32"
                        value={draft.body}
                        onChange={(e) =>
                          setEditing((prev) => ({
                            ...prev,
                            [msg.id]: { ...prev[msg.id], body: e.target.value },
                          }))
                        }
                      />
                      <div className="flex gap-2">
                        <Button size="sm" onClick={() => saveEdit(msg.id)} disabled={isBusy}>
                          Save
                        </Button>
                        <Button
                          size="sm"
                          variant="ghost"
                          onClick={() => cancelEdit(msg.id)}
                        >
                          Cancel
                        </Button>
                      </div>
                    </>
                  ) : (
                    <>
                      <p className="text-xs text-zinc-500 font-mono">
                        Subject: {msg.subject}
                      </p>
                      <pre className="text-sm text-zinc-200 whitespace-pre-wrap font-sans bg-zinc-800 rounded p-3">
                        {msg.body}
                      </pre>
                      <div className="flex gap-2">
                        <Button
                          size="sm"
                          onClick={() => handleApprove(msg.id)}
                          disabled={isBusy}
                        >
                          Approve &amp; Send
                        </Button>
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => startEdit(msg)}
                          disabled={isBusy}
                        >
                          Edit
                        </Button>
                        <Button
                          size="sm"
                          variant="destructive"
                          onClick={() => handleReject(msg.id)}
                          disabled={isBusy}
                        >
                          Reject
                        </Button>
                      </div>
                    </>
                  )}
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}
    </div>
  );
}
