"""Record fetch outcomes separately from verified prices and their history."""
import json
import os
import time
from collections import Counter
from datetime import timezone
from email.utils import parsedate_to_datetime


class Attempts:
    def __init__(self, folder, store):
        self.path = folder / (store + ".checks")
        self.enabled = bool(os.getenv("DH_SWEEP"))
        previous = json.loads(self.path.read_text()) if self.enabled and self.path.exists() else {}
        self.records = previous.get("records", {})
        self.resume_at = previous.get("resume_at", 0)
        self.current = {}
        self.siblings = previous.get("siblings", {})

    def pause(self, response):
        raw = str(response.headers.get("Retry-After", ""))
        try:
            deadline = time.time() + int(raw)
        except ValueError:
            try:
                deadline = parsedate_to_datetime(raw).astimezone(timezone.utc).timestamp()
            except (ValueError, TypeError, OverflowError):
                deadline = time.time() + 3600
        self.resume_at = max(self.resume_at, deadline)

    def queue(self, tasks, key):
        """Retry confirmed stock-outs later. Rotate failed pages behind untouched ones."""
        now = time.time()
        if self.resume_at > now:
            return []
        def prior(task):
            return self.records.get(str(key(task)), [0, ""])
        queue = [task for task in tasks if prior(task)[1] not in ("unavailable", "not_found") or
                 now - prior(task)[0] >= 18 * 3600]
        return sorted(queue, key=lambda task: prior(task)[0])

    def note(self, key, status):
        if status != "skipped":
            self.current[str(key)] = status
            self.records[str(key)] = [int(time.time()), status]

    def finish(self, store, due):
        counts = Counter(self.current.values())
        counts["not_attempted"] = max(0, due - len(self.current))
        print(f"[{store}] Page outcomes: {dict(counts)}", flush=True)
        if self.enabled:
            self.path.write_text(json.dumps({
                "records": {k: v for k, v in self.records.items() if time.time()-v[0] < 7*86400},
                "resume_at": self.resume_at,
                "siblings": {k: v for k, v in self.siblings.items() if time.time()-v[1] < 14*86400},
            }))
        return dict(counts)
