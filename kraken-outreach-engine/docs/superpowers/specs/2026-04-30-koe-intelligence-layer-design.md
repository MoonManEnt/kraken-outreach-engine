# K-OE Intelligence Layer — Design Spec

**Date:** 2026-04-30
**Status:** Approved — ready for implementation planning
**Sprint:** 5 (follows Sprint 4: Proposal Agent + GHL sync)

---

## Goal

Transform K-OE from a workflow engine (moves contacts through stages on a schedule) into a pipeline machine with judgment: knowing which prospects to prioritize, detecting signals that a company is ready to buy, generating truly unique personalized outreach for every prospect, and learning from every won/lost deal to get sharper over time.

---

## Architecture

### Agent Inventory (8 Total)

| # | Agent | Status | Sprint |
|---|-------|--------|--------|
| 1 | ProspectingAgent | Built | 1 |
| 2 | EnrichmentAgent | Built (+ upgrade) | 1 / 5 |
| 3 | OutreachAgent | Planned | 2 |
| 4 | ReplyHandlingAgent | Planned | 3 |
| 5 | ProposalAgent | Planned | 4 |
| 6 | SignalDetectionAgent | New | 5 |
| 7 | PersonalizationAgent | New | 5 |
| 8 | LearningAgent | New | 5 |

**Architectural constraint:** All agents communicate only through the database and Celery queues. No direct agent-to-agent calls. Agents 6–8 follow the same `BaseAgent` pattern established in Sprint 1.

---

## Sales Motion

**Primary:** Fast Track — cold email → 1–2 calls → proposal → signed SOW. 2–4 weeks.

**Secondary:** Nurture Track — intro call → POC/demo → champion → proposal → SOW. 6–10 weeks. Applied to Mid-Market accounts and any prospect where signals indicate longer evaluation cycle.

**Track assignment:** Set automatically on enrichment based on tier + signals. Overridable manually in the UI.

**Closing definition:** Signed consulting contract / SOW. All agent scoring, learning, and outcome tracking optimizes toward this moment.

**Human-in-the-loop:** Every outbound touch (first email and all follow-ups) requires explicit approval before sending. The AI drafts; you decide. No autonomous sequences.

### Sequence Cadences

| Track | Touches | Schedule |
|-------|---------|----------|
| Fast Track | 3 max | Day 1, 5, 12 |
| Nurture Track | 5 max | Day 1, 5, 12, 21, 35 |

A reply at any point pauses the sequence and routes to ReplyHandlingAgent.

---

## Target Universe

| Tier | Revenue | Employees | Primary Contact Types | Default Track |
|------|---------|-----------|----------------------|---------------|
| 1 — SMB (Primary) | $2M–$50M | 10–200 | Owner, Founder, Co-Founder, President, CEO | Fast |
| 2 — Mid-Market | $50M–$500M | 200–1,000 | CTO, CDO, VP Strategy, Managing Partner, Principal | Fast → Nurture |
| 3 — Enterprise (Open) | $500M+ | 1,000+ | SVP, C-suite sponsor | Nurture |

---

## Data Source Layer

### Build Order

**Build first — Firecrawl**
Universal scraping foundation. Converts any URL into clean structured data without a dedicated API. Powers SoS scraping, Google Business Profile, company blogs, press releases, niche job boards. One integration unlocks every source without an API.

**Phase 1 — Core Signal Sources (Sprint 5)**

| Source | What It Provides | Feeds |
|--------|-----------------|-------|
| TheirStack | Funding + hiring + tech stack in one API | H1, H2 signals; ICP scoring |
| BuiltWith | Technographics — CRM, marketing stack, cloud infra | ICP scoring; tech angle for personalization |
| UserGems | Webhook-native exec/champion change tracking | H3 signal; contact re-targeting |
| Exa / Tavily | Agent-native AI search; replaces brittle RSS/news | H4 signal; hot-mode research for PersonalizationAgent |

**SMB Moat — Competitors Won't Build This (Phase 1 via Firecrawl)**

| Source | What It Provides |
|--------|-----------------|
| State SoS filings | Business registration, officers, entity type, newly registered companies before Apollo indexes them |
| Google Business Profile | Revenue proxies (review volume, category), employee count signals, operational status for sub-$10M SMBs |

**Phase 2 — When Volume Justifies**

| Source | When to Add |
|--------|------------|
| Bombora | After 6+ months of closed-won data validates that Bombora intent correlates with VPG ICP. Adds pre-intent discovery and top-of-funnel prioritization. |

**Existing (no changes needed)**
Apollo.io (prospect pull), Gmail API (send/reply), GHL (nightly push sync), pgvector (personalization profiles).

---

## Priority Scoring

Every prospect carries a `priority_score` (0–100; 100+ = immediate send). Updated by SignalDetectionAgent on every run.

```
Base score:
  SMB (Tier 1)        = 30
  Mid-Market (Tier 2) = 20
  Enterprise (Tier 3) = 10

Hot signals:
  TheirStack: funding round announced     +40
  TheirStack: 3+ AI/data/automation hires +35
  UserGems: exec/VP hire (< 60 days)      +35
  Exa/Tavily: AI intent signal in press   +30
  Internal: peer company became VPG client +25

Warm signals:
  Gmail: email opened                     +15
  BuiltWith: no AI tooling in stack       +15
  TheirStack: headcount growth > 20% YoY +10
  SoS: new business filing                +10

Score >= 100: immediate send queue (bypass batch cycle)
Score 75–99: hot — same-day queue
Score 40–74: warm — next batch
Score < 40:  base — standard rotation
```

---

## Agent 6 — SignalDetectionAgent

**Schedule:** Celery beat every 4 hours + UserGems webhook listener (real-time)

**Inputs:** All enriched, non-disqualified prospects

**Logic:**
1. For each prospect: query TheirStack (funding + hiring + tech), BuiltWith (tech stack), UserGems webhook buffer (exec changes)
2. Run Exa/Tavily search: `"[company] AI OR automation OR digital transformation"` — last 30 days
3. For SMB tier: Firecrawl SoS page + Google Business Profile if not previously scraped
4. Evaluate each result against scoring rules
5. Write detected signals to `prospect_signals`
6. Update `prospects.priority_score`, `prospects.hot_signal_fired_at` (if hot), `prospects.tech_stack` (JSONB from BuiltWith)

**Writes:** `prospect_signals`, `prospects.priority_score`, `prospects.hot_signal_fired_at`, `prospects.tech_stack`, `prospects.tier`, `agent_runs`

**EnrichmentAgent upgrade:** BuiltWith technographics and SoS verification added to Sprint 1 enrichment step. ICP scoring gains tech-stack dimension from day one of Sprint 5.

---

## Agent 7 — PersonalizationAgent

**Schedule:** On-demand — called by OutreachAgent when a draft is needed

**Inputs:** Prospect ID + signal context from OutreachAgent

**Depth modes (determined by priority score):**

| Mode | Score Threshold | Research | Latency | Cost |
|------|----------------|----------|---------|------|
| Hot | ≥ 75 | Live Exa research + full tech profile + top-3 pgvector matches | ~5s | ~$0.05 |
| Warm | 40–74 | Industry vocab + contact tone + 1 pgvector match | ~2s | ~$0.02 |
| Base | < 40 | Contact tone profile only | ~1s | ~$0.01 |

**Logic:**
1. Receive prospect ID + touch number
2. Build context fingerprint via Entropy Engine (see below)
3. Fetch industry vocab cluster from pgvector (`industry_vocab` namespace)
4. Fetch contact-type tone profile from pgvector (`contact_tone` namespace)
5. Semantic search: top-3 winning messages (hot), top-1 (warm), none (base) from `winning_messages` namespace
6. If hot mode: run Exa/Tavily live research query
7. Assemble full context pack → call Claude API (Sonnet) with fingerprint-shaped system prompt
8. Return draft + confidence score → write to `message_drafts`

**Writes:** `message_drafts` (new draft row with `context_pack` JSONB containing full fingerprint)

---

## Entropy Engine

A multi-dimensional context matrix built into PersonalizationAgent. Produces a unique context fingerprint per prospect + touch combination. Claude generates natural language within that fingerprint's structural space. **13.2 billion+ unique structural combinations** — no two prospects ever receive the same message.

### 10 Variation Dimensions

| Dim | Name | Variants |
|-----|------|----------|
| D1 | Opening Hook Type | 8: bold observation, provocative question, signal reference, peer story, trend framing, compliment-pivot, shared frustration, contrarian take |
| D2 | Signal Angle | 30: 10 signal types × 3 framing angles (urgency / opportunity / risk) |
| D3 | Industry Positioning | 60: 12 verticals × 5 sub-angles each |
| D4 | Contact Tone Profile | 12: see full profile list below |
| D5 | Tech Stack Angle | 20: derived from BuiltWith data (Salesforce-heavy, no CRM, HubSpot, legacy, no AI tooling, etc.) |
| D6 | Evidence / Proof Type | 6: named client result, anonymous stat, industry analogy, cost-of-inaction, peer benchmark, time-to-value |
| D7 | CTA Style | 8: direct ask, value-first, low-commitment, curiosity, urgency, peer referral, forwardable, open question |
| D8 | Tone Register | 5: peer, expert, partner, challenger, advisor |
| D9 | Message Length / Structure | 4: ultra-short (3 lines), short (5–7 lines), medium (2 paragraphs), detailed (3 paragraphs + list) |
| D10 | Timing / Context Frame | 4: early in journey, mid-evaluation, post-signal urgency, reactivation |

**Combination space:** 8 × 30 × 60 × 12 × 20 × 6 × 8 × 5 × 4 × 4 = **13,271,040,000**

### Fingerprint Generation

```python
from random import Random

def build_fingerprint(prospect, touch_number: int) -> dict:
    seed = hash(f"{prospect.id}:{touch_number}")
    rng = Random(seed)
    return {
        "D1": rng.choice(HOOK_TYPES),
        "D2": pick_signal_angle(prospect, rng),
        "D3": pick_industry_angle(prospect, rng),
        "D4": prospect.contact_role,           # deterministic from contact data
        "D5": pick_tech_angle(prospect, rng),  # derived from BuiltWith JSONB
        "D6": rng.choice(EVIDENCE_TYPES),
        "D7": pick_cta(prospect, touch_number, rng),
        "D8": pick_register(prospect, rng),
        "D9": pick_length(prospect, touch_number, rng),
        "D10": pick_timing_frame(prospect, rng),
    }
```

Seed is deterministic: same prospect + same touch number always produces the same fingerprint. Touch 2 gets a provably different fingerprint from Touch 1 because `touch_number` changes the seed.

The full fingerprint is stored in `message_drafts.context_pack` (JSONB) for every draft — fully auditable and learnable.

---

## Contact Type Profiles (12 Total)

All stored in pgvector `contact_tone` namespace. SMB-tier profiles seeded at deploy.

**New — SMB Tier**

| Profile | Tone Characteristics | Primary Hook |
|---------|---------------------|--------------|
| Owner | Relationship-first, skeptical of jargon, personal conviction drives budget | "most owners we talk to are doing this manually right now" |
| President | Operationally-minded, accountable above, wants proof of execution | "what would it mean if this ran without you touching it" |
| Founder | Vision-driven, fast-moving, allergic to slow, loves "unfair advantage" | "built this because I kept seeing founders solve this the hard way" |
| Co-Founder | Peer-to-peer, background-dependent (BuiltWith informs technical vs. business angle) | "what does your co-founder think about tackling this now vs. later" |
| Managing Partner | P&L-focused, time-scarce, impressed by specificity, PE-adjacent | "partners we work with usually bring us in after one bad hire cycle" |
| Principal | Analytical, technical evaluator, wants methodology credibility | "happy to share the technical architecture before we get on a call" |

**Existing**

| Profile | Tone Characteristics |
|---------|---------------------|
| CEO | Business outcome first, short, direct, peer-level |
| CTO / CDO | Technical credibility required, stack-specific references |
| VP Operations | Process-pain framing, time-to-value, risk-averse |
| VP Strategy | Trend-aware, 3–5 year thinking, competitive moat framing |
| Chief of Staff | Gatekeeper framing — make it easy for them to sell it upward |
| VP / Dir of Sales | Pipeline velocity, quota framing, revenue-first |

---

## Agent 8 — LearningAgent

**Schedule:** Celery beat nightly at 2am

**Logic:**
1. Pull all `message_drafts` where `processed_by_learning = false`
2. For each: diff `ai_body` vs. `sent_body` — extract what changed (words swapped, sentences cut, hooks rewritten)
3. Tag diff with prospect context: industry, contact type, signal type, tier, entropy fingerprint
4. Weight by outcome: `sow_signed` > `replied` > `opened` > `ignored`
5. Call Claude to extract vocabulary patterns and structural rules from weighted diffs
6. Upsert extracted patterns into three pgvector namespaces
7. Mark drafts `processed_by_learning = true`

**What gets stored in pgvector:**

| Namespace | Content | Updated |
|-----------|---------|---------|
| `industry_vocab` | Per-vertical: phrases that got cut (too generic), phrases added (industry-specific), top subject line patterns | Nightly |
| `contact_tone` | Per contact type: sentence length, formality score, hook preference, CTA style derived from edit patterns | Nightly |
| `winning_messages` | Full text of every sent message that received a reply — embedded with full context metadata | Per-reply-event |

**Cold start:** `contact_tone` seeded with 7 hand-crafted baseline profiles. `winning_messages` seeded with 10 VPG-style example messages. Both loaded via `seed_personalization.py` at first deploy.

---

## Data Model

### New Tables

**`prospect_signals`**
```
id                UUID        PK
prospect_id       UUID        FK → prospects (indexed)
signal_type       VARCHAR     funding / hiring / exec_change / ai_intent / peer_client / tech_gap / sos_new / growth
signal_source     VARCHAR     TheirStack / UserGems / Exa / Firecrawl / Internal
signal_data       JSONB       raw payload
score_delta       INTEGER     points added
detected_at       TIMESTAMPTZ indexed
expires_at        TIMESTAMPTZ NULL = permanent; hot signals expire 90 days
acted_upon        BOOLEAN     true once outreach drafted for this signal
```

**`message_drafts`**
```
id                    UUID        PK
prospect_id           UUID        FK → prospects
touch_number          INTEGER     1 = first email
ai_subject            TEXT        AI-generated subject
ai_body               TEXT        AI-generated body
sent_subject          TEXT        final version (NULL until approved)
sent_body             TEXT        final version after edit
context_pack          JSONB       signals, depth_mode, fingerprint, pgvector match IDs
depth_mode            VARCHAR     hot / warm / base
status                VARCHAR     pending / approved / edited / rejected / sent (indexed)
outcome               VARCHAR     NULL / replied / opened / ignored / sow_signed
processed_by_learning BOOLEAN     false until LearningAgent ingests
created_at            TIMESTAMPTZ
approved_at           TIMESTAMPTZ
sent_at               TIMESTAMPTZ
```

**`sequences`**
```
id              UUID        PK
prospect_id     UUID        FK → prospects (UNIQUE — one active sequence per prospect)
track           VARCHAR     fast / nurture
current_touch   INTEGER
max_touches     INTEGER     fast=3, nurture=5 (configurable via ICP settings)
status          VARCHAR     active / paused / completed / replied / opted_out (indexed)
next_touch_at   TIMESTAMPTZ
started_at      TIMESTAMPTZ
paused_reason   VARCHAR     awaiting_approval / replied / manual_hold
```

**`personalization_profiles`**
```
id                  UUID        PK
profile_type        VARCHAR     industry_vocab / contact_tone / winning_message
profile_key         VARCHAR     e.g. "pe_portfolio" / "cto" / "saas_smb" (indexed)
version             INTEGER     increments each nightly update
sample_count        INTEGER     how many triples this profile is based on
profile_data        JSONB       vocab lists, tone signals, avg sentence length, top hooks
pgvector_namespace  VARCHAR     pointer to pgvector collection
last_updated_at     TIMESTAMPTZ
```

### Modified Table

**`prospects`** — 5 new columns (all additive, nullable, no backfill needed):
```
priority_score      INTEGER     DEFAULT 0 (indexed — queue sorts by this constantly)
track               VARCHAR     fast / nurture
hot_signal_fired_at TIMESTAMPTZ NULL until a hot signal fires
tech_stack          JSONB       BuiltWith result
tier                VARCHAR     smb / mid_market / enterprise
```

### pgvector Namespaces (3 Collections)

All use `text-embedding-3-small` (1536-dim) with HNSW index.

| Namespace | Keys | Seeded |
|-----------|------|--------|
| `industry_vocab` | pe_portfolio, saas_smb, professional_services, logistics, healthcare_ops, retail_ops, construction, legal, financial_services, manufacturing, real_estate, hospitality | No — built from edit history |
| `contact_tone` | owner, president, founder, co_founder, managing_partner, principal, ceo, cto_cdo, vp_ops, vp_strategy, chief_of_staff, vp_sales | Yes — 7 baseline + 5 new SMB profiles at deploy |
| `winning_messages` | Full context metadata per message | Yes — 10 VPG-style examples at deploy |

### Migration Strategy

One Alembic async migration file per sprint. All 5 new `prospects` columns are additive and nullable — existing Sprint 1 rows default to `priority_score=0, tier=NULL, track=NULL`. Four new tables are create-only. pgvector extension already enabled (Sprint 1). Seed data loaded via `seed_personalization.py` run once after migration.

---

## Approval Queue UI

### Layout

Two-panel view: priority queue list (left) + draft detail (right).

**Queue list panel:**
- Sorted by `priority_score DESC` — hot prospects always surface first
- Hot items (score ≥ 75): red left border
- Warm items (40–74): amber left border
- Each item shows: company, contact name + type, signals fired summary, touch number + track

**Draft detail panel (top to bottom):**
1. **Signal context card** — priority score, tier/track, revenue band, all signals that fired with links to raw source
2. **Prospect strip** — company, contact, tech stack, email verification status
3. **Entropy fingerprint** (collapsed by default) — all 10 dimension draws for this draft
4. **Subject field** — editable inline
5. **Body field** — editable inline; diff captured automatically on blur
6. **Diff preview** — shows what changed vs. AI original (feeds LearningAgent)
7. **Action bar** — Approve & Send / Edit & Approve / Skip / Remove from sequence

### Action Behaviors

| Action | Effect |
|--------|--------|
| Approve & Send | Sends current field content (edited or original). Sets `status=sent`, `approved_at`. Sequence advances. |
| Skip | Drops item to bottom of queue. Sequence stays paused. |
| Remove from sequence | Sets `sequences.status=paused`, adds `disqualification_flags` entry. |
| Edit (any field) | Diff captured on blur. Stored in `sent_body` / `sent_subject`. No extra step needed. |

### Diff Capture & Learning

Every keystroke in the draft field is diffed against the AI original on blur. The diff is stored in `message_drafts.sent_body` automatically — no action required. Approve with zero edits is also signal (draft was right). LearningAgent picks up all unprocessed drafts nightly.

### Follow-up Touch Behavior

Touch N+1 only enters the draft queue after Touch N is approved and sent. Each touch gets a provably different entropy fingerprint (seed includes `touch_number`). Fast Track follow-ups never read like copies of the first email.

---

## Out of Scope (Sprint 5)

- Bombora integration (Phase 2 — needs closed-won data first)
- Fine-tuned model training (Phase 3 — needs 6+ months of edit history)
- LinkedIn direct message sending (channel requires separate OAuth + API approval)
- Automated call scheduling (requires calendar integration — Sprint 6+)

---

## Open Questions (Resolved During Brainstorm)

| Question | Decision |
|----------|----------|
| What does "closing" mean? | Signed SOW — all scoring optimizes toward this |
| Primary sales motion? | Fast Track (A), with Nurture (B) elements for Mid-Market |
| Target tiers? | Tier 1 SMB ($2M–$50M) primary, Tier 2 Mid-Market open, Tier 3 Enterprise open |
| Hot vs. warm signals? | Both active — hot re-queues to top immediately, warm elevates in rotation |
| Multi-touch autonomy? | First email: approval queue. Every subsequent touch: also requires approval. No autonomous sequences. |
| Personalization depth? | Hybrid — signal strength determines depth mode (hot/warm/base) + Entropy Engine for uniqueness |
| Personalization approach? | Approach 2: PersonalizationAgent + LearningAgent (LLM-powered, collects data for future fine-tuning) |
