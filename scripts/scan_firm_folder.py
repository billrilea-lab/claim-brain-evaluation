#!/usr/bin/env python3
"""
Claim Brain Evaluation — folder scanner (LemDev)
Local only. No network. No file contents leave this machine.
Reads filenames, sizes, extensions and (for .txt/.md/.csv) keyword presence.
Writes PAOS-UPGRADE.md into the scanned folder root.

Usage: python3 scan_firm_folder.py /path/to/firm-folder [--out PAOS-UPGRADE.md]
Grades are evidence counts, not opinions: every grade cites what was found.
"""
import os, sys, re, collections, datetime, pathlib

SKIP_DIRS = {'.git', '__pycache__', 'node_modules', '.venv', 'venv'}
TEXT_EXT = {'.txt', '.md', '.csv', '.eml'}

ASPECTS = {
    "Intake": {
        "keywords": ["intake", "new claim", "fnol", "loss notice", "sign up", "signup", "prospect"],
        "file_hints": ["intake", "fnol", "loss"],
    },
    "Email & Communications": {
        "keywords": ["carrier", "adjuster", "correspondence", "follow up", "follow-up", "14 day", "touch"],
        "file_hints": ["email", "mail", "letter", "correspondence", "eml"],
    },
    "Policy Reading": {
        "keywords": ["policy", "declarations", "dec page", "endorsement", "coverage", "exclusion", "deductible"],
        "file_hints": ["policy", "dec", "endorsement"],
    },
    "Claim Record / CRM": {
        "keywords": ["claim number", "claim #", "status", "pipeline", "crm", "spreadsheet", "tracker"],
        "file_hints": ["claim", "tracker", "crm", "pipeline", "status"],
    },
    "Documents & Photos": {
        "keywords": ["photo", "estimate", "xactimate", "scope", "invoice", "proof of loss"],
        "file_hints": ["photo", "estimate", "scope", "invoice", "proof"],
    },
    "Agents & Automation": {
        "keywords": ["automation", "agent", "skill", "prompt", "workflow", "template"],
        "file_hints": ["agent", "skill", "prompt", "template", "workflow"],
    },
}

def grade(found_files, keyword_hits):
    score = (1 if found_files >= 1 else 0) + (1 if found_files >= 5 else 0) + (1 if keyword_hits >= 3 else 0)
    return ["NOT FOUND", "STARTED", "PARTIAL", "WORKING"][score], score

def main():
    if len(sys.argv) < 2:
        print("Usage: scan_firm_folder.py <firm-folder> [--out NAME]"); return 2
    root = pathlib.Path(sys.argv[1]).expanduser().resolve()
    out_name = "PAOS-UPGRADE.md"
    if "--out" in sys.argv:
        out_name = sys.argv[sys.argv.index("--out") + 1]
    if not root.is_dir():
        print(f"Not a folder: {root}"); return 2

    ext_counts = collections.Counter()
    total_files = total_bytes = 0
    aspect_files = {k: 0 for k in ASPECTS}
    aspect_hits = {k: collections.Counter() for k in ASPECTS}
    samples = {k: [] for k in ASPECTS}

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            p = pathlib.Path(dirpath) / fn
            try: size = p.stat().st_size
            except OSError: continue
            total_files += 1; total_bytes += size
            ext_counts[p.suffix.lower() or "(none)"] += 1
            low = fn.lower()
            for name, spec in ASPECTS.items():
                if any(h in low for h in spec["file_hints"]):
                    aspect_files[name] += 1
                    if len(samples[name]) < 3: samples[name].append(fn)
            if p.suffix.lower() in TEXT_EXT and size <= 2_000_000:
                try: text = p.read_text(errors="ignore").lower()
                except OSError: continue
                for name, spec in ASPECTS.items():
                    for kw in spec["keywords"]:
                        if kw in text: aspect_hits[name][kw] += 1

    today = datetime.date.today().strftime("%m/%d/%Y")
    lines = []
    lines.append("# PAOS-UPGRADE.md — Claim Brain Evaluation")
    lines.append(f"\nGenerated: {today} · Folder: `{root}` · By: Claim Brain Evaluation (LemDev), local scan, no data sent anywhere")
    lines.append(f"\n**Folder totals (counted, not estimated):** {total_files} files, {total_bytes/1_048_576:.1f} MB")
    lines.append("\nFile types: " + ", ".join(f"{e} {c}" for e, c in ext_counts.most_common(12)))
    lines.append("\n## Grades — evidence first")
    lines.append("\n| Area | Grade | Files found | Keywords found | Sample evidence |")
    lines.append("|---|---|---:|---:|---|")
    weakest = []
    for name in ASPECTS:
        g, score = grade(aspect_files[name], sum(aspect_hits[name].values()))
        if score <= 1: weakest.append(name)
        ev = "; ".join(samples[name]) or "—"
        lines.append(f"| {name} | {g} | {aspect_files[name]} | {sum(aspect_hits[name].values())} | {ev} |")
    lines.append("\nGrades mean: NOT FOUND = no evidence in the folder · STARTED = a trace · PARTIAL = real material, no system · WORKING = volume + language of a working process. A grade is only as good as the folder scanned — scan a copy of the real working folder for a real grade.")
    lines.append("\n## The gaps that cost money first")
    if weakest:
        for w in weakest: lines.append(f"- **{w}** — little or no evidence found. In a PA firm this is where follow-ups slip, facts get re-typed, and clocks get missed.")
    else:
        lines.append("- No area graded at zero. The upgrade is connection, not rescue: one record that writes itself from intake, mail and documents, with every fact cited to its source.")
    lines.append("\n## Upgrade plan (in order)")
    lines.append("1. **One claim record that writes itself** — intake, email and documents land on the claim. Nobody re-types. Every fact carries its source (document + page).")
    lines.append("2. **Claim Memory index** — only four lines allowed: FACT + source / MISSING / CONFLICT (both sides cited) / TASK with a date. No AI conclusions on coverage, causation or value.")
    lines.append("3. **Agents with jobs, not chatbots** — each agent: a name, a job, a person it reports to, limits, skills, a schedule. Drafts only where a human must send. See the Agent Org Chart in the Claim Brain Evaluation pack.")
    lines.append("4. **Prove-on-3, then backfill** — describe a missing field once; the agent fills it on 3 claims with citations, a human approves, then it backfills the rest.")
    lines.append("5. **Second-user wall** — an agent sees only what its person may see. Two firms / two books never mix.")
    lines.append("\n## Next step")
    lines.append("This plan works DIY. It works faster on PAOS by LemDev — the local claim system built on exactly this design: $129.00/month to start, no tiers, your data stays on your machines.")
    lines.append("Contact: desk@lemdev.com · Publisher: LemDev")
    lines.append("\n*Evaluation method: filename + extension census of every file, keyword presence in text files under 2 MB. No file contents were copied or transmitted.*")

    out = root / out_name
    out.write_text("\n".join(lines) + "\n")
    print(f"Wrote {out} ({total_files} files scanned)")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
