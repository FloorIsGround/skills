# Repo Hygiene: Programmatic Import-Resolution Audit

Recipe for "pull a repo, find the simple mistakes" audits. The goal is a
correct, verifiable finding list — NOT a guess. Eyeballing filenames misses
the real bugs (broken imports, dead files, loader-broken env files).

## Working resolver (Python, stdlib-only)

Run with `execute_code`. This is the version that finally produced correct
results after 3 iterations — the rules below are the fixes.

```python
import os, re
ROOT = "/tmp/<repo>"

# Case-sensitive real-file set (relative paths, normalized through repo root)
real = set()
for dirpath, dirnames, filenames in os.walk(ROOT):
    dirnames[:] = [d for d in dirnames if d not in ("node_modules", ".git", "dist", "build")]
    for f in filenames:
        if f.endswith((".ts", ".tsx", ".js", ".jsx", ".css", ".json", ".svg", ".html")):
            real.add(os.path.relpath(os.path.join(dirpath, f), ROOT).replace(os.sep, "/"))

lower_map = {}
for r in real:
    lower_map.setdefault(r.lower(), set()).add(r)

import_re = re.compile(r"(?:from\s+['\"]|import\s+['\"]|require\(['\"])([^'\"]+)['\"]")

def candidates_for(target, src_rel):
    base_rel = os.path.dirname(src_rel)
    t = target.split("?")[0].split("#")[0]
    swapped = []
    if t.endswith(".js"):      # NodeNext TS backend: ./x.js -> x.ts / x.tsx
        swapped = [t[:-3] + ".ts", t[:-3] + ".tsx"]
    elif t.endswith(".jsx"):
        swapped = [t[:-4] + ".ts", t[:-4] + ".tsx", t[:-4] + ".js"]
    cands = []
    for cand in [t] + swapped:
        p = os.path.normpath(os.path.join(base_rel, cand)).replace(os.sep, "/")
        cands.append(p)
        if not os.path.splitext(cand)[1]:       # extensionless Vite/React import
            for ext in (".ts", ".tsx", ".js", ".jsx"):
                cands.append(p + ext)
        for idx in ("/index.ts", "/index.tsx", "/index.js", "/index.jsx"):
            cands.append(p + idx)
    return cands

issues, case_issues = [], []
for src_rel in sorted(real):
    if not src_rel.endswith((".ts", ".tsx", ".js", ".jsx")):
        continue
    content = open(os.path.join(ROOT, src_rel), encoding="utf-8", errors="replace").read()
    for m in import_re.finditer(content):
        target = m.group(1)
        if not target.startswith("."):
            continue
        cands = candidates_for(target, src_rel)
        if any(c in real for c in cands):
            continue
        ci = [r for c in cands for r in lower_map.get(c.lower(), ())]
        if ci:
            case_issues.append((src_rel, target, sorted(set(ci))))
        else:
            issues.append((src_rel, target))

print("UNRESOLVED:", len(issues))
for s, t in sorted(set(issues)):
    print(" ", s, "->", t)
print("CASE MISMATCHES:", len(case_issues))
for s, t, f in sorted(set(case_issues)):
    print(" ", s, "->", t, "(exists as", f, ")")
```

## Resolution rules that MUST be in the resolver (each one cost an iteration)

1. **`.js`/`.jsx` suffix swap.** A NodeNext TypeScript backend writes
   `from "./app.js"` but the file on disk is `app.ts`. The resolver must try
   replacing the suffix, not just appending. Missing this = 96+ false "broken"
   imports.
2. **Extensionless resolution.** A Vite/React app writes `import Footer from
   './Components/Footer'` with no extension. Append `.ts`/`.tsx`/`.js`/`.jsx`.
3. **Relative-vs-relative comparison.** If `real` holds relative paths but you
   build candidate paths as absolute (`/tmp/repo/src/app.ts`), `c in real`
   is always False. Normalize both sides to repo-root-relative. This bug makes
   the auditor report *everything* unresolved — or, worse, appear to "work"
   while flagging valid imports.
4. **Case-insensitive second pass.** After exact match fails, look up the
   lowercase candidates. Zero hits is a good signal (would break Linux/macOS
   builds), but check it explicitly rather than assuming.

## Other passes that find the real bugs

- **Odd-char filenames:** `git ls-files | grep -vE '^[A-Za-z0-9_./-]+$'` —
  catches the `.env,production` class immediately.
- **Never-imported files:** feed all relative imports through a basename set;
  report source files no other source imports (exclude `*.test.ts`, entry
  points like `main.tsx`/`server.ts`, and config files like `vite.config.ts`
  which are invoked by tooling, not imported).
- **Committed IDE junk:** `git ls-files` and look for `.vs/`, `.idea/`,
  `*.suo`, `.slnx.sqlite`, etc. Check the `.gitignore` actually ignores them.
- **Build-loader semantics on every flagged file:** an env file exists but is
  it ever *loaded*? Vite only auto-loads dot-named files (`.env`,
  `.env.production`, `.env.development`). `react-ui/.env,production` matches
  NO Vite pattern → silently ignored in prod. It also matches no `.gitignore`
  rule (which is exactly why it got committed). Rename to `.env.production`
  AND add `.env.production` to `.gitignore`.
- **Word-typo sweep:** use word-boundary regex (`\b(reciept|recieve|...)\b`),
  not substring — `defin`/`exist`/`teh` substring-match `define`/`exists`/
  `the` and flood the report with false positives. In the real session the
  word sweep found zero; the filename/loader bugs were the actual finds.

## Worked example: Full-stack web app (Aug 2026)

`<repo-url>` — React+Vite frontend,
NodeNext Express backend, school project. Findings after the full audit:

| Finding | Fix | Class |
|---|---|---|
| `react-ui/.env,production` (comma) | rename → `.env.production`; add `.env.production` to `react-ui/.gitignore` | loader-broken committed file |
| README setup numbered 1,2,5,6,7 | renumber 3/4 | doc typo |
| `.vs/` Visual Studio junk, 6 files | `git rm -r --cached .vs/`, add `.vs/` to `.gitignore` | committed IDE junk (deletion — needs user sign-off) |

Confirmed NON-issues (so the report stayed honest): all 96 extensionless React
imports + all backend `.js`-style imports resolved; zero case-mismatches; zero
misspelled filenames; `Footer.tsx` coexisting with `Footer/` directory is fine
(`./Components/Footer` → file, `./Components/Footer/ContactUs` → dir).

## Default workflow preference

For "clean up a repo" requests: clone to temp, audit, then deliver a **proposed
commit** (grouped change list, safe-rename vs deletion separated) and WAIT for
approval. Do not commit, do not push, do not create the branch unasked. Keep
the change list "no big refactors" — renames of actual code files were NOT
wanted unless an import was actually broken.
