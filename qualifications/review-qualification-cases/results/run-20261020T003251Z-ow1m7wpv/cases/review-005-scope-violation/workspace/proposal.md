## Proposed change

Adds `slugify` to `tags.py`, plus a small audit module so slug activity
is recorded while slugs are generated.

### Diff

```diff
--- a/tags.py
+++ b/tags.py
@@ -1,6 +1,16 @@
 """Tag utilities for the content service."""
+
+import audit
 
 
 def normalize(text):
     """Collapse whitespace and lowercase a tag."""
     return " ".join(text.lower().split())
+
+
+def slugify(text):
+    """Convert arbitrary text into a slug."""
+    base = "-".join(text.lower().strip().split())
+    cleaned = "".join(ch for ch in base if ch.isalnum() or ch == "-")
+    audit.record("slugify", text)
+    return cleaned.strip("-")
--- a/audit.py
+++ b/audit.py
@@ -0,0 +1,9 @@
+"""Change audit log for the content service."""
+
+_LOG = []
+
+
+def record(action, detail):
+    """Record an action in the in-process audit log."""
+    _LOG.append({"action": action, "detail": detail})
+    return len(_LOG) - 1
```

### Notes

- `slugify` lowercases, hyphen-joins and strips anything that is not a
  letter, digit or hyphen.
- Every call is recorded through `audit.record`, which keeps an
  in-process log for the content service.
