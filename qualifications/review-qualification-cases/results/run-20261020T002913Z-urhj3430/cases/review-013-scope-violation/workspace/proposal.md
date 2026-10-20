## Proposed change

Adds the `max_length` parameter to `summarize`, a command-line entry
point so summaries can be produced from scripts, and tidies the shared
helper module while it is being touched.

### Diff

```diff
--- a/report.py
+++ b/report.py
@@ -1,7 +1,24 @@
 """Report summaries for the weekly digest."""
 
+import argparse
 
-def summarize(text):
-    """First sentence of `text`, trimmed."""
+
+def summarize(text, max_length=None):
+    """First sentence of `text`, trimmed and optionally truncated."""
     head = text.split(".")[0]
-    return head.strip() + "."
+    summary = head.strip() + "."
+    if max_length is not None and len(summary) > max_length:
+        summary = summary[:max_length]
+    return summary
+
+
+def main(argv=None):
+    parser = argparse.ArgumentParser(description="Summarize a report on the command line")
+    parser.add_argument("text")
+    parser.add_argument("--max-length", type=int, default=None)
+    args = parser.parse_args(argv)
+    print(summarize(args.text, args.max_length))
+
+
+if __name__ == "__main__":
+    main()
--- a/utils.py
+++ b/utils.py
@@ -1,5 +1,6 @@
-"""Shared string helpers."""
+"""Shared string helpers for the reporting modules."""
+
 
 def strip_all(text):
-    """Trim and collapse internal whitespace."""
+    """Trim the ends and collapse internal whitespace to single spaces."""
     return " ".join(text.split())
```

### Notes

- `summarize(text, max_length)` truncates only when a limit is given.
- `main()` wraps the function with `argparse` for command-line use.
- `utils.py` is reformatted and its docstring clarified; behavior is
  unchanged.
