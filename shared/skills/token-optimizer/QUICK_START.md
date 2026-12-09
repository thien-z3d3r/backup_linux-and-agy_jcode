# Token Optimizer - Quick Start Guide

## 5-Minute Quick Start

### The Three Rules

1. **Grep before read** - Always search before loading
2. **Delegate files >500 lines** - Keep main context clean
3. **Never read generated files** - package-lock, dist/, node_modules/

### Immediate Wins

#### Win 1: Use grep instead of read (95% savings)

```bash
# ❌ BEFORE: 50,000 tokens
read package-lock.json

# ✅ AFTER: 50 tokens
grep "react" package-lock.json --context 2
```

#### Win 2: Delegate large file analysis (98% savings)

```typescript
// ❌ BEFORE: 100,000 tokens in main context
const content = await read('large-component.tsx');
const issues = analyze(content);

// ✅ AFTER: 2,000 tokens in main context
const issues = await task({
  description: "Analyze component",
  prompt: "Review large-component.tsx. Return only: issues found, line numbers",
  subagent_type: "general"
});
```

#### Win 3: Batch edits without reading (90% savings)

```bash
# ❌ BEFORE: 30,000 tokens (read 10 files)
for file in *.ts; do
  read $file
  edit $file
done

# ✅ AFTER: 3,000 tokens (edit directly)
grep -l "oldPattern" *.ts | xargs -I {} edit {} "oldPattern" "newPattern"
```

## Decision Tree

```
Need to work with a file?
├─ Is it >500 lines?
│  ├─ Yes → DELEGATE to subagent
│  └─ No → Continue
├─ Is it generated? (package-lock, dist/, node_modules/)
│  ├─ Yes → USE grep or jq, NEVER read
│  └─ No → Continue
├─ Need to search for something?
│  ├─ Yes → USE grep first
│  └─ No → Continue
├─ Need to modify?
│  ├─ Yes → EDIT directly (don't read first)
│  └─ No → Read with offset/limit
```

## Cheat Sheet

### Common Operations

| Task | Wrong Way | Right Way | Savings |
|------|-----------|-----------|---------|
| Find dependency | `read package-lock.json` | `grep "react" package-lock.json` | 99.9% |
| List files | `ls -la node_modules/` | `glob "node_modules/@types/*"` | 99.7% |
| Check errors | `read error.log` | `grep ERROR error.log \| tail -20` | 99% |
| Search codebase | `find . -name "*.ts" -exec cat {} \;` | `grep -r "pattern" src/` | 99.5% |
| Update multiple files | Read each, edit, write | `grep -l pattern * \| xargs edit` | 90% |

### File Size Guidelines

| Lines | Action |
|-------|--------|
| <50 | OK to read directly |
| 50-200 | Consider grep first |
| 200-500 | Use grep or offset/limit |
| >500 | **MUST delegate to subagent** |
| Generated | **NEVER read** |

### Generated Files (NEVER READ)

- `package-lock.json` → Use grep
- `yarn.lock` → Use grep
- `dist/**/*` → Don't read built files
- `build/**/*` → Don't read built files
- `.next/**/*` → Don't read framework output
- `node_modules/**/*` → Use glob with specific patterns
- `*.min.js` → Don't read minified code
- `*.bundle.js` → Don't read bundled code

## Your First Optimization

**Try this now:**

Instead of:
```bash
read package.json
```

Do this:
```bash
wc -l package.json  # Check size first
# If <50 lines, OK to read
# If >50 lines, use grep or jq for specific fields
jq '.dependencies' package.json
```

**Result**: You just saved ~500 tokens if it was a large file.

## Common Mistakes to Avoid

1. ❌ Reading logs files directly
   - ✅ Use `tail` or `grep` instead

2. ❌ Reading all files to find one pattern
   - ✅ Use `grep -r` with pattern first

3. ❌ Using `ls -la` on large directories
   - ✅ Use `glob` with specific patterns

4. ❌ Reading files multiple times
   - ✅ Cache results, don't re-read

5. ❌ Reading full test output
   - ✅ Filter to failures only with grep

## Emergency Context Save

If your context is almost full:

```typescript
// 1. Stop what you're doing
// 2. Delegate remaining work to subagent
await task({
  description: "Continue efficiently",
  prompt: "Complete [task] using grep and targeted operations only. Return summary.",
  subagent_type: "general"
});
// 3. Exit gracefully
```

## Measure Your Success

Track one task today:

```markdown
## Task: [Name]

### Before
- Operations: [list what you did]
- Estimated tokens: [number]

### After (with optimization)
- Operations: [list what you did]
- Estimated tokens: [number]

### Savings
- Tokens saved: [number]
- Percentage: [%]
```

## Next Steps

1. ✅ Apply the three rules to your next task
2. 📖 Read ANTIPATTERNS.md to learn what to avoid
3. 📊 Read CASE_STUDIES.md for real examples
4. 📈 Read MEASUREMENT.md to track your progress

## Remember

> **"Grep before read, delegate large files, never touch generated files."**

These three rules alone save 90%+ tokens.

---

**Related**: See SKILL.md for complete guide.
