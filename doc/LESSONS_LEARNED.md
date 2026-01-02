# Lessons Learned

### Enhanced Storage Schema Migration
- **Date:** 2025-12-30
- **Category:** Config
- **Problem:** Need to add new columns to existing SQLite database without losing data
- **Root Cause:** Original schema only stored URL, content, news_date, store_date
- **Solution:** Added `_migrate_schema()` method that uses `PRAGMA table_info` to detect missing columns and `ALTER TABLE ADD COLUMN` to add them with defaults
- **Takeaway:** Always implement auto-migration for SQLite schema changes to maintain backward compatibility

---

### Scan Loop MAX_ARTICLES Logic
- **Date:** 2025-12-30
- **Category:** Bug
- **Problem:** MAX_ARTICLES limited total URLs processed, not new articles analyzed. If many URLs were already stored, fewer new articles got analyzed.
- **Root Cause:** Loop used `search_results[:MAX_ARTICLES]` which sliced before checking storage
- **Solution:** Changed loop to iterate all results and break only when `articles_analyzed >= MAX_ARTICLES`
- **Takeaway:** When implementing limits, clarify whether the limit applies to input (URLs to check) or output (new items processed)

---

### Search Results Date Sorting
- **Date:** 2025-12-30
- **Category:** Question
- **Problem:** User wanted to prioritize analyzing newest articles first
- **Root Cause:** Search results were returned in arbitrary order from the API
- **Solution:** Added client-side sorting with `all_results.sort(key=lambda x: x.get("date") or "", reverse=True)` to put newest first
- **Takeaway:** When external APIs don't support date filtering/sorting, implement client-side sorting after fetching results

---

### PowerShell Command Chaining Syntax
- **Date:** 2025-12-30
- **Category:** Config
- **Problem:** Commands using `&&` failed in PowerShell with "not a valid statement separator" error
- **Root Cause:** PowerShell uses `;` for command chaining, not `&&` (which is bash syntax)
- **Solution:** Use semicolon `;` instead of `&&` for sequential commands in PowerShell
- **Takeaway:** Be aware of shell-specific syntax differences when running commands on Windows

---

### Trusted Source Whitelist Filtering Too Restrictive
- **Date:** 2025-12-31
- **Category:** Config
- **Problem:** Only 2 out of 44 search results were analyzed because most sources were rejected as "untrusted"
- **Root Cause:** Initial trusted sources list was too narrow (only ~12 domains), rejecting common sources like yahoo.com, fool.com
- **Solution:** Expanded TRUSTED_SOURCES in source_config.py to include more financial/tech news sites with appropriate tier weights
- **Takeaway:** When implementing source filtering, start with a broader list and tighten later based on quality assessment

---

### Indicator-Based Scoring Removes LLM From Final Calculation
- **Date:** 2025-12-31
- **Category:** Question
- **Problem:** How to combine source weights with indicator weights for final probability calculation
- **Root Cause:** User wanted deterministic, explainable scoring rather than LLM-generated probability
- **Solution:** Changed calculate_probability to: (1) group articles by indicator, (2) weighted avg by source_weight per indicator, (3) apply indicator weights for final score
- **Takeaway:** Deterministic calculations are more transparent and debuggable than LLM-generated aggregations

---

### Previously Analyzed Articles Missing Details
- **Date:** 2025-12-31
- **Category:** Bug
- **Problem:** Previously analyzed articles showed only title, no summary/signals
- **Root Cause:** Skip event only passed URL and title, not stored article data
- **Solution:** Added get_article_by_url() to fetch stored data; updated scanner to include full details in skip events
- **Takeaway:** When skipping previously processed items, still fetch and display their stored data for consistency

---

### Failed LLM Analysis Should Not Be Stored
- **Date:** 2025-12-31
- **Category:** Bug
- **Problem:** Articles with "Analysis failed" were stored in DB, showing as "previously analyzed" on next scan with bad data
- **Root Cause:** save_article was called unconditionally after analyze_article, even on failure
- **Solution:** (1) Added retry logic (2 attempts) for JSON extraction, (2) Return analysis_failed flag on failure, (3) Skip storing if flag is set, (4) Added delete_failed_articles() cleanup method
- **Takeaway:** Add explicit success/failure flags to analysis results and gate storage on success

---

### Skipped Articles Not Included in Probability Calculation
- **Date:** 2025-12-31
- **Category:** Bug
- **Problem:** Final probability was 0% despite 15 skipped articles with high risk scores (50%+); only 5 new articles were considered
- **Root Cause:** Probability calculation filtered to only `is_new=True` articles, ignoring valuable historical data from previously analyzed articles
- **Solution:** Changed filter from `a.is_new and a.indicator_score > 0` to `a.indicator_score > 0` to include all analyses
- **Takeaway:** When aggregating scores, consider whether historical/cached data should contribute to the final result

---

### Search API Payload Format Mismatch
- **Date:** 2025-12-29
- **Category:** Bug
- **Problem:** Search API returned 422 Unprocessable Entity error
- **Root Cause:** Payload used `{"query": "string"}` but API expected `{"keywords": ["string"]}`
- **Solution:** Changed payload from single string to list format: `{"keywords": [query]}`
- **Takeaway:** Always verify API payload schema against documentation; list vs string types matter

---

### LLM Response Contains Thinking Text Before JSON
- **Date:** 2025-12-29
- **Category:** Bug
- **Problem:** JSON parsing failed because LLM included reasoning/thinking text before the actual JSON
- **Root Cause:** LLM model outputs thought process before structured response
- **Solution:** Created `extract_json()` helper that uses regex to find JSON array/object within text, handles markdown code blocks
- **Takeaway:** Never assume LLM returns pure JSON; always use robust extraction that handles preamble text

---

### Search API Returns Data But Parsed As 0 Results
- **Date:** 2025-12-29
- **Category:** Bug
- **Problem:** Search API returned 200 OK with 9000+ bytes but code reported 0 results
- **Root Cause:** Code expected `data.get("results")` but API returned `{"queries": [{"response": {...}}]}`
- **Solution:** Added debug logging to inspect response structure, then parsed `queries[].response.results`
- **Takeaway:** When API returns success but data seems empty, log and inspect the actual response structure

---

### Pydantic Validation Error Float to Int
- **Date:** 2025-12-29
- **Category:** Bug
- **Problem:** ScanResult raised validation error: "got a number with a fractional part" for bubble_probability
- **Root Cause:** LLM returned 33.5 (float) but Pydantic model expected int
- **Solution:** Wrapped value with `int()`: `bubble_probability=int(probability_result.get("bubble_probability", 0))`
- **Takeaway:** Always cast LLM numeric outputs to expected types; LLMs don't guarantee integer responses

---

### Gemini API 503 Overload Errors
- **Date:** 2025-12-29
- **Category:** Bug
- **Problem:** LLM calls failed with 503 UNAVAILABLE "model is overloaded"
- **Root Cause:** Gemini backend was temporarily overloaded
- **Solution:** Added retry logic with exponential backoff (1s, 2s, 4s delays, max 3 attempts) using `is_retryable_error()` helper
- **Takeaway:** Always implement retry with backoff for external API calls; transient failures are common

---
