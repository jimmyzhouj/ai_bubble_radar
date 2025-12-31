# Algorithm Optimization Proposals

Proposals to improve the accuracy of AI bubble burst probability calculation.

---

## Current Limitations

| Issue | Impact |
|-------|--------|
| Quantity over quality | Analyzing 15 random URLs wastes tokens on low-value sources |
| No source credibility weighting | Blog post treated same as Reuters |
| Analysis is stateless | Each scan is independent, doesn't leverage history |
| Simple averaging | No time decay or signal clustering |

---

## Proposal 1: Trusted Source Whitelist

**Status:** ⬜ Not Started

Prioritize known credible sources instead of searching broadly:

| Tier | Weight | Examples |
|------|--------|----------|
| Tier 1 | 1.0 | Reuters, Financial Times, WSJ, Bloomberg |
| Tier 2 | 0.8 | TechCrunch, The Information, Ars Technica |
| Tier 3 | 0.6 | Verified industry analysts |

**Implementation**: Add source domain matching and weight relevance score by source tier.

**Effort:** Low | **Impact:** High

---

## Proposal 2: Indicator-Based Scoring

**Status:** ⬜ Not Started

Score each indicator separately (per `background.md`), then calculate weighted average:

| Indicator | Weight |
|-----------|--------|
| OpenAI revenue growth | 30% |
| OpenAI paid users | 25% |
| OpenAI active users | 15% |
| Hyperscaler capex cuts | 20% |
| Nvidia miss/guide-down | 10% |

```
Final Score = Σ (indicator_score × weight)
```

LLM scores each indicator individually → more transparent and auditable.

**Effort:** Medium | **Impact:** High

---

## Proposal 3: Fewer Articles, Deeper Analysis

**Status:** ⬜ Not Started

Change from 15 shallow analyses to **5-8 deep analyses**:
- Focus on high-credibility sources only
- Extract more structured data: specific numbers, quotes, dates
- Cross-reference claims between articles

**Effort:** Low | **Impact:** Medium

---

## Proposal 4: Historical Context Integration

**Status:** ⬜ Not Started

Use historical articles from database:

1. Analyze 5-8 new articles from trusted sources
2. Load last 30 days of stored articles
3. LLM compares: "What changed since last month?"
4. Detect trends: Is sentiment worsening? Are signals clustering?

**Key insight**: Same signal in 5 articles over 2 weeks > single mention.

**Effort:** Medium | **Impact:** High

---

## Proposal 5: Time Decay

**Status:** ⬜ Not Started

Recent signals matter more:

| Age | Decay Factor |
|-----|--------------|
| < 7 days | 1.0 |
| 7-30 days | 0.7 |
| 30-90 days | 0.4 |
| > 90 days | 0.1 |

```
Effective_Score = Raw_Score × Decay_Factor
```

**Effort:** Low | **Impact:** Medium

---

## Proposal 6: Signal Clustering Detection

**Status:** ⬜ Not Started

Detect when multiple trusted sources report the same signal within a short window:

```
Example:
  Dec 28: FT reports "OpenAI revenue miss"
  Dec 29: Bloomberg reports "OpenAI financing difficulty"
  Dec 30: Reuters reports "OpenAI cash burn concerns"
  
→ Cluster detected: 3 sources, 3 days → High confidence signal
```

**Effort:** High | **Impact:** Medium

---

## Priority Matrix

| Priority | Proposal | Effort | Impact |
|----------|----------|--------|--------|
| 1 | Trusted source whitelist | Low | High |
| 2 | Indicator-based scoring | Medium | High |
| 3 | Fewer articles, deeper analysis | Low | Medium |
| 4 | Historical context integration | Medium | High |
| 5 | Time decay | Low | Medium |
| 6 | Signal clustering | High | Medium |

---

## Open Questions

1. **Trusted sources list**: What sources do you consider most reliable?
2. **Historical window**: How far back should we look? (30/60/90 days?)
3. **Indicator priority**: Any specific indicator more important to you?

---

## Discussion Notes

*(Add discussion notes here as we review each proposal)*
