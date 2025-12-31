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
