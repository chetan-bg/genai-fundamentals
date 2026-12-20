import json
import os
import re
import sys

ALLOWED_EXT = re.compile(
    r"\.(cs|csproj|sln|kt|kts|java|swift|m|mm|h|plist|entitlements|gradle|json|config|xml|ya?ml|ts|tsx|js|py|go)$",
    re.I,
)
SKIP_DIRS = {".git", "bin", "obj", "build", "DerivedData", "Pods", "node_modules"}
SKIP_FILES = re.compile(r"(package-lock\.json|yarn\.lock|pnpm-lock\.yaml)$", re.I)


def main() -> None:
    source_dir = sys.argv[1] if len(sys.argv) > 1 else "/data/source"
    out_file = sys.argv[2] if len(sys.argv) > 2 else "/data/output/source-bundle.json"
    max_chars = int(sys.argv[3]) if len(sys.argv) > 3 else 90000

    parts, used, included, skipped = [], 0, 0, 0

    for base, dirs, files in os.walk(source_dir):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in sorted(files):
            if not ALLOWED_EXT.search(name) or SKIP_FILES.search(name):
                skipped += 1
                continue
            full_path = os.path.join(base, name)
            rel_path = os.path.relpath(full_path, source_dir).replace("\\", "/")
            try:
                with open(full_path, "r", encoding="utf-8", errors="replace") as fh:
                    content = fh.read()
            except OSError:
                skipped += 1
                continue

            header = f"\n--- FILE: {rel_path} ---\n"
            remaining = max_chars - used - len(header)
            if remaining <= 200:
                skipped += 1
                continue

            snippet = content[:remaining] + "\n... [TRUNCATED]" if len(content) > remaining else content
            parts.append(header + snippet)
            used += len(header) + len(snippet)
            included += 1

    os.makedirs(os.path.dirname(out_file), exist_ok=True)
    payload = {
        "sourceDir": source_dir,
        "filesIncluded": included,
        "filesSkipped": skipped,
        "charsSent": used,
        "bundle": "\n".join(parts),
    }
    with open(out_file, "w", encoding="utf-8") as fh:
        json.dump(payload, fh)
    print(json.dumps({"outFile": out_file, "filesIncluded": included, "charsSent": used}))


if __name__ == "__main__":
    main()