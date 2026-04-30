import { fetchICPs } from "@/lib/api-client";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";

export default async function SettingsPage() {
  let icps: Array<Record<string, unknown>> = [];
  try {
    icps = await fetchICPs();
  } catch {
    icps = [];
  }

  return (
    <div className="max-w-2xl space-y-6">
      <h1 className="text-2xl font-bold">Settings</h1>

      <section>
        <h2 className="text-sm font-semibold text-zinc-400 uppercase tracking-wide mb-3">
          ICP Definitions
        </h2>
        <div className="space-y-3">
          {icps.length === 0 && (
            <p className="text-zinc-500 text-sm">No active ICP definitions found. Run the seed script.</p>
          )}
          {icps.map((icp: any) => (
            <Card key={String(icp.id)} className="bg-zinc-900 border-zinc-800">
              <CardHeader className="pb-2">
                <CardTitle className="text-base flex items-center justify-between">
                  {String(icp.name)}
                  <Badge variant={icp.active ? "default" : "secondary"}>
                    {icp.active ? "Active" : "Inactive"}
                  </Badge>
                </CardTitle>
              </CardHeader>
              <CardContent className="text-sm text-zinc-400 space-y-1">
                <p><span className="text-zinc-300">Industries:</span> {(icp.industry_filters as any)?.values?.join(", ")}</p>
                <p><span className="text-zinc-300">Revenue:</span> {(icp.revenue_band_filters as any)?.values?.join(", ")}</p>
                <p><span className="text-zinc-300">Geography:</span> {(icp.geography_filters as any)?.values?.join(", ")}</p>
                <p><span className="text-zinc-300">Roles:</span> {(icp.role_title_filters as any)?.values?.join(", ")}</p>
              </CardContent>
            </Card>
          ))}
        </div>
      </section>

      <section>
        <h2 className="text-sm font-semibold text-zinc-400 uppercase tracking-wide mb-3">
          Default Decisions
        </h2>
        <Card className="bg-zinc-900 border-zinc-800">
          <CardContent className="pt-4 text-sm space-y-2">
            <Config label="Prospecting Source" value="Apollo.io" env="PROSPECTING_PROVIDER" />
            <Config label="Email Sender" value="Gmail API" env="EMAIL_SENDER" />
            <Config label="Outreach Approval" value="Required on all" env="OUTREACH_REQUIRE_APPROVAL" />
            <Config label="Orchestration" value="Celery + Redis" env="ORCHESTRATION_BACKEND" />
            <Config label="GHL Sync" value="Nightly push-only" env="GHL_SYNC_MODE" />
          </CardContent>
        </Card>
      </section>
    </div>
  );
}

function Config({ label, value, env }: { label: string; value: string; env: string }) {
  return (
    <div className="flex justify-between items-center py-1 border-b border-zinc-800 last:border-0">
      <div>
        <span className="text-zinc-200">{label}</span>
        <span className="ml-2 text-xs text-zinc-500 font-mono">{env}</span>
      </div>
      <Badge variant="outline" className="text-xs">{value}</Badge>
    </div>
  );
}
