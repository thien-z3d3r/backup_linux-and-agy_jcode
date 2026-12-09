# Watermark & Rubbish Hygiene (Autorun Active)

Deterministic cleanup runs automatically after file writes/edits via `PostToolUse` hooks (Layer A invisible Unicode, exotic spaces, AI generator tags, SVG/HTML/DOCX/ODT/image provenance metadata).

When generating or finalizing **user-facing prose** (docs, READMEs, reports, copy, emails, UI text) or **files created via shell commands** (`.docx`, `.odt`, `.pdf`, `.svg`, `.png`, `.jpg`, `.webp`):
- Avoid formulaic AI filler/cadence ("delve into", "rich tapestry", "plays a pivotal role", "seamlessly integrates", "it is important to note", etc.) and vary sentence rhythm naturally (Layer B).
- For shell-generated documents, images, or prose artifacts, run `remove-claude-marks` (`clean_file.py`) or `clean-user-facing-text` before finishing.
- Preserve code, commands, identifiers, URLs, citations, and required disclosures verbatim; never claim a rewrite certifies "human-written" or defeats secret-key vendor detectors.
