const BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export async function fetchProspects(stage?: string) {
  const url = new URL(`${BASE}/prospects`);
  if (stage) url.searchParams.set("stage", stage);
  const res = await fetch(url.toString(), { cache: "no-store" });
  if (!res.ok) throw new Error("Failed to fetch prospects");
  return res.json();
}

export async function fetchProspect(id: string) {
  const res = await fetch(`${BASE}/prospects/${id}`, { cache: "no-store" });
  if (!res.ok) throw new Error("Failed to fetch prospect");
  return res.json();
}

export async function triggerProspecting(icpId: string, maxResults = 50) {
  const res = await fetch(`${BASE}/admin/trigger/prospecting`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ icp_id: icpId, max_results: maxResults }),
  });
  if (!res.ok) throw new Error("Failed to trigger prospecting");
  return res.json();
}

export async function triggerEnrichment(limit = 20) {
  const res = await fetch(`${BASE}/admin/trigger/enrichment`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ limit }),
  });
  if (!res.ok) throw new Error("Failed to trigger enrichment");
  return res.json();
}

export async function fetchICPs() {
  const res = await fetch(`${BASE}/admin/icps`, { cache: "no-store" });
  if (!res.ok) throw new Error("Failed to fetch ICPs");
  return res.json();
}
