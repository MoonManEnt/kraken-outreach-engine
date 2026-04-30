import { fetchProspect } from "@/lib/api-client";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Separator } from "@/components/ui/separator";
import Link from "next/link";

type Props = { params: Promise<{ id: string }> };

export default async function ProspectDetail({ params }: Props) {
  const { id } = await params;
  const p = await fetchProspect(id);

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <div className="flex items-center gap-3">
        <Link href="/pipeline" className="text-zinc-400 hover:text-white text-sm">&larr; Pipeline</Link>
      </div>

      <Card className="bg-zinc-900 border-zinc-800">
        <CardHeader>
          <CardTitle className="flex items-center justify-between">
            <span>{p.company_name}</span>
            <Badge>{p.pipeline_stage}</Badge>
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <Section title="Contact">
            <Field label="Name" value={p.contact_name} />
            <Field label="Role" value={p.contact_role} />
            <Field label="Email" value={p.contact_email} />
            <Field label="Email Verified" value={p.contact_email_verified ? "Yes" : "No"} />
            <Field label="LinkedIn" value={p.linkedin_url} />
          </Section>

          <Separator className="border-zinc-800" />

          <Section title="Company">
            <Field label="Domain" value={p.company_domain} />
            <Field label="Industry" value={p.industry} />
            <Field label="Revenue" value={p.revenue_band} />
            <Field label="Geography" value={p.geography} />
          </Section>

          {p.disqualification_flags && (
            <>
              <Separator className="border-zinc-800" />
              <Section title="Disqualification Flags">
                <pre className="text-xs text-red-400 bg-zinc-950 rounded p-3 overflow-auto">
                  {JSON.stringify(p.disqualification_flags, null, 2)}
                </pre>
              </Section>
            </>
          )}

          <Separator className="border-zinc-800" />
          <Section title="Metadata">
            <Field label="Source" value={p.source} />
            <Field label="Enrichment Status" value={p.enrichment_status} />
            <Field label="Created" value={new Date(p.created_at).toLocaleString()} />
          </Section>
        </CardContent>
      </Card>
    </div>
  );
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div>
      <h3 className="text-xs font-semibold uppercase tracking-wide text-zinc-500 mb-2">{title}</h3>
      <dl className="space-y-1">{children}</dl>
    </div>
  );
}

function Field({ label, value }: { label: string; value?: string | null | boolean }) {
  if (value === undefined || value === null || value === "") return null;
  return (
    <div className="flex gap-2 text-sm">
      <dt className="text-zinc-400 min-w-32">{label}</dt>
      <dd className="text-zinc-100 truncate">{String(value)}</dd>
    </div>
  );
}
