"use client";

import { useEffect, useState } from "react";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { fetchProspects, triggerProspecting, triggerEnrichment } from "@/lib/api-client";
import Link from "next/link";

const STAGES = [
  "Discovered",
  "Enriched",
  "Contacted",
  "Engaged",
  "Qualified",
  "Proposal-Ready",
  "Proposal-Sent",
];

const STAGE_COLORS: Record<string, string> = {
  Discovered: "bg-zinc-700",
  Enriched: "bg-blue-900",
  Contacted: "bg-indigo-900",
  Engaged: "bg-violet-900",
  Qualified: "bg-emerald-900",
  "Proposal-Ready": "bg-amber-900",
  "Proposal-Sent": "bg-orange-900",
};

type Prospect = {
  id: string;
  company_name: string;
  contact_name: string;
  contact_role: string | null;
  pipeline_stage: string;
  disqualification_flags: Record<string, unknown> | null;
};

export default function KanbanBoard({ icpId }: { icpId?: string }) {
  const [prospects, setProspects] = useState<Prospect[]>([]);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const data = await fetchProspects();
      setProspects(data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const handleTriggerProspecting = async () => {
    if (!icpId) return;
    setRunning(true);
    try {
      await triggerProspecting(icpId);
      setTimeout(load, 3000);
    } finally {
      setRunning(false);
    }
  };

  const handleTriggerEnrichment = async () => {
    setRunning(true);
    try {
      await triggerEnrichment();
      setTimeout(load, 3000);
    } finally {
      setRunning(false);
    }
  };

  const byStage = (stage: string) => prospects.filter((p) => p.pipeline_stage === stage);

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold">Pipeline</h1>
        <div className="flex gap-2">
          {icpId && (
            <Button size="sm" onClick={handleTriggerProspecting} disabled={running}>
              Run Prospecting
            </Button>
          )}
          <Button size="sm" variant="outline" onClick={handleTriggerEnrichment} disabled={running}>
            Run Enrichment
          </Button>
          <Button size="sm" variant="ghost" onClick={load}>Refresh</Button>
        </div>
      </div>

      {loading ? (
        <p className="text-zinc-400">Loading...</p>
      ) : (
        <div className="flex gap-3 overflow-x-auto pb-4">
          {STAGES.map((stage) => {
            const cards = byStage(stage);
            return (
              <div key={stage} className="flex-none w-56">
                <div className={`rounded-t px-3 py-2 ${STAGE_COLORS[stage] ?? "bg-zinc-800"}`}>
                  <span className="text-xs font-semibold uppercase tracking-wide">{stage}</span>
                  <Badge variant="secondary" className="ml-2 text-xs">{cards.length}</Badge>
                </div>
                <div className="bg-zinc-900 rounded-b border border-zinc-800 min-h-32 p-2 space-y-2">
                  {cards.map((p) => (
                    <Link key={p.id} href={`/prospects/${p.id}`}>
                      <Card className="bg-zinc-800 border-zinc-700 hover:border-blue-500 transition-colors cursor-pointer">
                        <CardContent className="p-3">
                          <p className="text-sm font-medium truncate">{p.company_name}</p>
                          <p className="text-xs text-zinc-400 truncate">{p.contact_name}</p>
                          {p.contact_role && (
                            <p className="text-xs text-zinc-500 truncate">{p.contact_role}</p>
                          )}
                          {p.disqualification_flags && (
                            <Badge variant="destructive" className="mt-1 text-xs">Flagged</Badge>
                          )}
                        </CardContent>
                      </Card>
                    </Link>
                  ))}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
