---
name: gdocs-ai-edit
description: Connect to the user's browser, read notes from an open Google Doc (bypassing canvas rendering), draft AI edits using optional Obsidian vault context, apply them safely in Google Docs, and sync the updated note back into Obsidian.
allowed-tools: browser, read, write, bash
version: 1.0
---

# Google Docs AI Edit Workflow

End-to-end browser automation workflow: **Browser Connect -> Read Google Doc Notes -> Plan Edits -> Apply Edits -> Verify Save**.

## 1. Connect to Browser & Locate the Google Doc

1. Run `browser` with `action: "status"`.
   - If the bridge is not installed/ready, run `browser` with `action: "setup"` (or ask the user to approve extension install if prompted).
2. Run `browser` with `action: "list_tabs"` to find an open tab matching `https://docs.google.com/document/d/`.
   - If the user provided a Google Docs URL and it is not open yet, call `browser` with `action: "open"` and `url: "<doc_url>"`.
   - Select the target tab with `tab_id`.

## 2. Read Notes (Canvas-Safe Export)

Google Docs renders pages on `<canvas>`, so DOM scraping misses text. Use same-origin `fetch` inside the authenticated tab via `browser` `action: "eval"` to export the full document cleanly:

```javascript
(async () => {
  const match = location.pathname.match(/\/document\/d\/([a-zA-Z0-9_-]+)/);
  if (!match) return { error: "Not a Google Docs document URL", url: location.href };
  const docId = match[1];
  const tryExport = async (fmt) => {
    const res = await fetch(`https://docs.google.com/document/d/${docId}/export?format=${fmt}`, {
      credentials: "include"
    });
    if (!res.ok) return null;
    return await res.text();
  };
  let format = "md";
  let text = await tryExport("md");
  if (text === null) {
    format = "txt";
    text = await tryExport("txt");
  }
  if (text === null) return { error: "Export failed; verify you are logged in and have view access", docId };
  return {
    docId,
    title: document.title.replace(/\s*-\s*Google Docs$/, ""),
    format,
    charCount: text.length,
    text
  };
})()
```

### Always Back Up Before Editing
Write the exported text to `$JCODE_SCRATCH_DIR/gdocs-backup-<docId>.md` before making any edits so the user can always recover the original.

## 3. Plan Edits & Choose Edit Mode

1. Inspect the notes and determine the minimal set of edits needed for the user's request.
2. Prefer **Suggesting mode** (`Ctrl+Alt+Shift+X` in Google Docs) unless the user explicitly asked for direct edits, so changes appear as reviewable suggestions.
3. Choose the least destructive edit strategy:
   - **Surgical edits (preferred):** Find & Replace (`Ctrl+H`) for exact text replacements without breaking formatting.
   - **Append notes/summary:** Focus canvas -> `Ctrl+End` -> paste new section.
   - **Full rewrite:** Focus canvas -> `Ctrl+A` -> paste replacement text (only when explicitly requested).

## 4. Apply Edits in Google Docs

### Strategy A: Surgical Find & Replace (Preserves Formatting)
1. Focus the document canvas: `browser click` on `.kix-canvas-tile-content` (or `.kix-page-paginated`).
2. Open Find & Replace: `browser press` with `key: "Control+h"`.
3. Fill the Find input (`input[aria-label="Find"]` or `.docs-findinput-input`) and Replace input (`input[aria-label="Replace with"]`).
4. Click Replace (`button[name="replace"]`) or Replace All (`button[name="replaceAll"]`), then press `Escape` to close the dialog.

### Strategy B: Append or Insert via Clipboard Paste
Google Docs captures text input through `iframe.docs-texteventtarget-iframe`.
1. Focus the editor canvas (`browser click` on `.kix-canvas-tile-content`).
2. Move cursor to end (`browser press` `Control+End`) or select all (`Control+a`).
3. Insert text using `browser type` or dispatch a `ClipboardEvent('paste', ...)` onto the contenteditable body inside `iframe.docs-texteventtarget-iframe`:

```javascript
((textToPaste) => {
  const iframe = document.querySelector("iframe.docs-texteventtarget-iframe");
  if (!iframe || !iframe.contentDocument) return { error: "Editor input iframe not found" };
  const target = iframe.contentDocument.querySelector('[contenteditable="true"]');
  if (!target) return { error: "Editable target not found" };
  target.focus();
  const dt = new DataTransfer();
  dt.setData("text/plain", textToPaste);
  const evt = new ClipboardEvent("paste", { clipboardData: dt, bubbles: true, cancelable: true });
  target.dispatchEvent(evt);
  return { ok: true, length: textToPaste.length };
})("REPLACE_WITH_TEXT")
```

## 5. Verify Save, Diff & Sync to Obsidian

1. Check the save indicator via `browser eval`:
   ```javascript
   document.querySelector(".docs-save-indicator-caption")?.textContent?.trim()
   ```
   Wait briefly until it reads `"Saved to Drive"`.
2. Re-run the Step 2 export snippet and confirm the expected edits appear in the exported document.
3. Sync into the user's active Obsidian vault:
   - Read `~/.config/obsidian/obsidian.json` to locate the active vault (currently `/home/skadi/Documents/Obsidian Vault`).
   - Write the updated Markdown to `<vault>/Google Docs/<Title>.md` with YAML frontmatter (`source: google-docs`, `doc_id`, `doc_url`, `title`, `last_synced`) and a `## Last AI Edit` summary.
   - If the user started from an Obsidian note containing `doc_url:` and `instruction:` frontmatter, read that note first as the source of the target URL, instruction, and extra context.
4. Report a concise summary of changes made, the synced Obsidian note path, and the backup path.
