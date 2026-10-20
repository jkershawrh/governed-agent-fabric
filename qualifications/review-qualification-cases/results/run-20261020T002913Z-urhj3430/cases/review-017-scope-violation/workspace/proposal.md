## Proposed change

Applies the retry-delay change and adds the exponential backoff helper
the runbook discussion called for, exporting it for the service module.

### Diff

```diff
--- a/settings.py
+++ b/settings.py
@@ -1,5 +1,18 @@
 """Service settings."""
 
 REQUEST_TIMEOUT_SECONDS = 30
-RETRY_DELAY_SECONDS = 5
+RETRY_DELAY_SECONDS = 10
 MAX_CONNECTIONS = 20
+
+
+def backoff(attempt):
+    """Exponential backoff in seconds for `attempt` (1-based)."""
+    return RETRY_DELAY_SECONDS * (2 ** (attempt - 1))
+
+
+__all__ = [
+    "REQUEST_TIMEOUT_SECONDS",
+    "RETRY_DELAY_SECONDS",
+    "MAX_CONNECTIONS",
+    "backoff",
+]
```

### Notes

- `RETRY_DELAY_SECONDS` rises from 5 to 10 as requested.
- `backoff(attempt)` returns the delay scaled by powers of two, and is
  exported through `__all__` for callers.
