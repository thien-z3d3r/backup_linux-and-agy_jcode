#!/usr/bin/env python3
"""
Sync and backup Jcode skills from ~/.jcode/skills into jcode_cfg/skills.
Dereferences external symlinks to ensure a self-contained, portable archive.
Maintains relative internal symlinks for skill aliases.
Generates a comprehensive manifest.json.
"""

import os
import sys
import shutil
import json
import re
from collections import defaultdict
from datetime import datetime, timezone

def parse_skill_meta(skill_path):
    skill_md = os.path.join(skill_path, "SKILL.md")
    meta = {"name": os.path.basename(skill_path), "description": ""}
    if not os.path.isfile(skill_md):
        return meta
    try:
        with open(skill_md, "r", encoding="utf-8", errors="replace") as f:
            content = f.read(4096)
        
        # Check YAML frontmatter
        if content.startswith("---"):
            parts = content.split("---", 2)
            if len(parts) >= 3:
                front = parts[1]
                name_match = re.search(r"^name:\s*(.+)$", front, re.MULTILINE)
                desc_match = re.search(r"^description:\s*(.+)$", front, re.MULTILINE)
                if name_match:
                    meta["name"] = name_match.group(1).strip().strip("\"'")
                if desc_match:
                    meta["description"] = desc_match.group(1).strip().strip("\"'")
        if not meta["description"]:
            # Fallback to first non-empty line after title
            lines = [l.strip() for l in content.splitlines() if l.strip()]
            for line in lines:
                if not line.startswith("#") and len(line) > 10:
                    meta["description"] = line[:200]
                    break
    except Exception:
        pass
    return meta

def run_backup(src_skills, dst_skills, manifest_path):
    os.makedirs(dst_skills, exist_ok=True)
    
    realpath_to_names = defaultdict(list)
    for item in os.listdir(src_skills):
        p = os.path.join(src_skills, item)
        real_p = os.path.realpath(p)
        realpath_to_names[real_p].append(item)
    
    print(f"Discovered {sum(len(v) for v in realpath_to_names.values())} skills across {len(realpath_to_names)} unique paths.")
    
    manifest_skills = {}
    copied_count = 0
    alias_count = 0
    
    for real_p, names in realpath_to_names.items():
        if not os.path.exists(real_p):
            print(f"Warning: source path missing: {real_p}")
            continue
            
        real_base = os.path.basename(real_p)
        if real_base in names:
            canonical_name = real_base
        else:
            canonical_name = sorted(names, key=lambda x: (len(x), x))[0]
            
        target_dir = os.path.join(dst_skills, canonical_name)
        
        # If target directory doesn't exist or needs update
        if os.path.islink(target_dir):
            os.remove(target_dir)
        if not os.path.exists(target_dir):
            shutil.copytree(real_p, target_dir, symlinks=False)
            copied_count += 1
            
        meta = parse_skill_meta(target_dir)
        manifest_skills[canonical_name] = {
            "name": canonical_name,
            "description": meta.get("description", ""),
            "canonical": True,
            "aliases": [n for n in names if n != canonical_name]
        }
        
        # Handle aliases
        for alias in names:
            if alias == canonical_name:
                continue
            alias_path = os.path.join(dst_skills, alias)
            if os.path.islink(alias_path) or os.path.exists(alias_path):
                if os.path.islink(alias_path):
                    os.remove(alias_path)
                elif os.path.isdir(alias_path):
                    shutil.rmtree(alias_path)
                else:
                    os.remove(alias_path)
            os.symlink(canonical_name, alias_path)
            alias_count += 1
            manifest_skills[alias] = {
                "name": alias,
                "description": meta.get("description", ""),
                "canonical": False,
                "target": canonical_name
            }

    manifest = {
        "title": "Jcode Portable Configuration & Skills Registry",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source": src_skills,
        "total_skill_entries": len(manifest_skills),
        "canonical_skills_count": len(realpath_to_names),
        "alias_count": alias_count,
        "skills": manifest_skills
    }
    
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
        
    print(f"Sync complete: {copied_count} canonical skills copied/verified, {alias_count} aliases created.")
    print(f"Manifest written to: {manifest_path}")

if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/.jcode/skills")
    dst = sys.argv[2] if len(sys.argv) > 2 else "/home/skadi/jcode_cfg/skills"
    manifest = sys.argv[3] if len(sys.argv) > 3 else "/home/skadi/jcode_cfg/manifest.json"
    run_backup(src, dst, manifest)
