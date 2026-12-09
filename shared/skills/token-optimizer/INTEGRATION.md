# Integration Guide: Using Token Optimizer with Other Skills

## Overview

The token-optimizer skill enhances other skills by providing efficiency patterns. This guide shows how to combine token optimization with common workflows.

## Skill Combinations

### 1. Token Optimizer + Systematic Debugging

**Scenario**: Debug a production issue efficiently.

```bash
# ❌ NAIVE: Read all logs (500k tokens)
read production.log
read error.log
read access.log

# ✅ OPTIMIZED: Use token-optimizer patterns
# 1. Grep for errors first
grep "ERROR\|FATAL" production.log | tail -n 50

# 2. If pattern unclear, delegate to subagent
task({
  description: "Analyze error pattern",
  prompt: "Find root cause of errors in production.log. Return only: error type, frequency, suspected cause",
  subagent_type: "general"
})

# Token savings: 495,000 (99%)
```

### 2. Token Optimizer + Code Review

**Scenario**: Review changes across multiple files.

```bash
# ❌ NAIVE: Read all changed files (50k tokens)
git diff --name-only | xargs -I {} read {}

# ✅ OPTIMIZED: Review efficiently
# 1. Get summary of changes
git diff --stat

# 2. Review only substantial changes
git diff --unified=3 | grep -A 10 -B 10 "critical_function"

# 3. For large files, delegate detailed review
task({
  description: "Review auth.ts changes",
  prompt: "Review git diff for auth.ts. Flag: security issues, logic errors, test coverage gaps",
  subagent_type: "general"
})

# Token savings: 45,000 (90%)
```

### 3. Token Optimizer + Refactoring

**Scenario**: Refactor multiple files for consistency.

```bash
# ❌ NAIVE: Read all files, analyze, modify (100k tokens)
for file in $(find src -name "*.ts"); do
  content=$(read $file)
  analyze_and_refactor($content)
done

# ✅ OPTIMIZED: Target and batch
# 1. Find files needing refactor
grep -r "oldPattern" src/ --include="*.ts" -l

# 2. Edit directly without reading
for file in $(grep -r "oldPattern" src/ --include="*.ts" -l); do
  edit $file "oldPattern" "newPattern"
done

# 3. Verify with targeted tests
npm test -- --grep "refactored"

# Token savings: 95,000 (95%)
```

### 4. Token Optimizer + Testing

**Scenario**: Run tests and fix failures.

```bash
# ❌ NAIVE: Read full test output (20k tokens)
npm test > output.txt
read output.txt

# ✅ OPTIMIZED: Focus on failures
# 1. Run tests, capture only failures
npm test 2>&1 | grep -A 20 "FAIL\|Error" > failures.txt

# 2. Read minimal failure info
head -n 30 failures.txt

# 3. Fix each failure precisely
grep -n "expected.*received" failures.txt | while read line; do
  # Extract file and fix
  edit_precise_location
done

# Token savings: 18,000 (90%)
```

### 5. Token Optimizer + Documentation

**Scenario**: Generate API documentation from code.

```bash
# ❌ NAIVE: Read all API files (60k tokens)
for file in src/api/*.ts; do
  read $file
  extract_endpoints($file)
done

# ✅ OPTIMIZED: Delegate extraction
task({
  description: "Extract API documentation",
  prompt: "For each file in src/api/*.ts, return markdown table: method, path, params, response. No code.",
  subagent_type: "general"
})

# Result: 3k token summary vs 60k full reads
# Token savings: 57,000 (95%)
```

## Workflow Integration Patterns

### Pattern 1: Pre-Operation Check

**Before any file operation, check:**

```typescript
// Token optimizer checklist
async function beforeFileOperation(filePath: string) {
  // 1. Check file size
  const stats = await bash(`wc -l ${filePath}`);
  const lines = parseInt(stats.split(' ')[0]);
  
  if (lines > 500) {
    // Delegate to subagent
    return delegateToSubagent(filePath);
  }
  
  // 2. Check if generated file
  if (isGeneratedFile(filePath)) {
    // Use grep instead
    return useGrep(filePath);
  }
  
  // 3. Check if already read this session
  if (alreadyRead(filePath)) {
    // Use cached result
    return getCached(filePath);
  }
  
  // 4. OK to read
  return read(filePath);
}

function isGeneratedFile(path: string): boolean {
  const generated = [
    'package-lock.json',
    'yarn.lock',
    'dist/',
    'build/',
    '.next/',
    'node_modules/'
  ];
  return generated.some(g => path.includes(g));
}
```

### Pattern 2: Batch Operation Wrapper

**Combine multiple operations efficiently:**

```typescript
// Token optimizer batch pattern
async function batchFileUpdate(files: string[], pattern: string, replacement: string) {
  // Instead of: read each, modify, write each (high cost)
  // Do: find all locations, edit all at once (low cost)
  
  const locations = await grep(pattern, files.join(' '));
  
  for (const loc of locations) {
    await edit({
      filePath: loc.file,
      oldString: loc.match,
      newString: replacement
    });
  }
  
  // Token savings: 80-90% vs read-modify-write
}
```

### Pattern 3: Subagent Delegation Decision

**Decide when to delegate:**

```typescript
function shouldDelegate(task: Task): boolean {
  // Delegate if:
  return (
    task.fileSize > 500 ||           // Large file
    task.fileCount > 10 ||            // Many files
    task.type === 'analysis' ||       // Complex analysis
    task.isExploratory ||             // Unknown territory
    task.needsSummary                 // Need condensed output
  );
}

async function executeTask(task: Task) {
  if (shouldDelegate(task)) {
    return await delegateToSubagent(task);
  }
  return await executeDirectly(task);
}
```

## Real-World Integration Examples

### Example 1: Feature Development Workflow

```typescript
// Complete feature: Add authentication to API endpoints

// Step 1: Explore (delegate to save tokens)
const structure = await task({
  description: "Analyze API structure",
  prompt: "List all API routes in src/routes/. Return: file, route, current auth status",
  subagent_type: "explore"
});
// Cost: 2k tokens (vs 50k reading all files)

// Step 2: Implement (targeted edits)
const files = structure.noAuth; // From subagent result
for (const file of files) {
  await edit({
    filePath: file,
    oldString: 'router.post(',
    newString: 'router.post(\n  authMiddleware,\n  '
  });
}
// Cost: 1k tokens (vs 20k read-modify-write)

// Step 3: Verify (filter output)
const results = await bash('npm test -- --grep "auth" 2>&1 | grep -E "(PASS|FAIL)"');
// Cost: 200 tokens (vs 10k full output)

// Total: 3.2k tokens (vs 80k naive approach)
// Savings: 96%
```

### Example 2: Bug Fix Workflow

```typescript
// Bug: Authentication failing intermittently

// Step 1: Find error location (grep, don't read)
const errors = await grep('auth.*fail', 'logs/production.log', { 
  context: 5,
  limit: 10 
});
// Cost: 200 tokens (vs 100k reading full log)

// Step 2: Review relevant code (targeted read)
const relevant = await read('src/auth/middleware.ts', {
  offset: errors.lineNumber - 10,
  limit: 30
});
// Cost: 500 tokens (vs 5k full file)

// Step 3: Fix (precise edit)
await edit({
  filePath: 'src/auth/middleware.ts',
  oldString: 'if (token) {',
  newString: 'if (token && token.valid) {'
});
// Cost: 200 tokens

// Total: 900 tokens (vs 105k naive)
// Savings: 99%
```

### Example 3: Refactoring Workflow

```typescript
// Refactor: Rename function across codebase

// Step 1: Find all usages (grep, not read all)
const usages = await grep('oldFunctionName', 'src/**/*.ts', {
  include: '*.ts'
});
// Cost: 500 tokens (vs 50k reading all files)

// Step 2: Batch rename (edit all at once)
for (const usage of usages) {
  await edit({
    filePath: usage.file,
    oldString: 'oldFunctionName',
    newString: 'newFunctionName',
    replaceAll: true
  });
}
// Cost: 2k tokens (vs 30k read-modify-write)

// Step 3: Verify (targeted tests)
await bash('npm test -- --grep "newFunctionName" 2>&1 | grep -v "PASS" || echo "All pass"');
// Cost: 200 tokens (vs 15k full output)

// Total: 2.7k tokens (vs 95k naive)
// Savings: 97%
```

## Best Practice Summary

### Always Do

✅ **Grep before read** - Find what you need first
✅ **Delegate large files** - >500 lines to subagent
✅ **Batch operations** - Combine similar tasks
✅ **Filter outputs** - Only see what matters
✅ **Cache results** - Don't re-read same file
✅ **Check file size** - Know before you read
✅ **Use targeted edits** - No need to read full file

### Never Do

❌ **Read generated files** - package-lock, dist/, node_modules/
❌ **Read before grep** - Search first, read if needed
❌ **Repeat operations** - Cache and reuse results
❌ **Full directory listings** - Use glob with patterns
❌ **Verbose outputs** - Filter to essentials
❌ **Sequential when parallel** - Batch independent ops
❌ **Large file analysis in main context** - Always delegate

## Integration Checklist

Before starting any task:

- [ ] Identified which skills apply
- [ ] Checked if token optimizer patterns apply
- [ ] Determined delegation strategy
- [ ] Planned grep/glob usage
- [ ] Considered batch operations
- [ ] Estimated token usage
- [ ] Prepared fallback if context fills

## Measuring Integration Success

Track improvements when combining skills:

```markdown
## Task: [Name]
**Skills Used**: token-optimizer + [other-skill]

### Without Integration
- Approach: [naive approach]
- Token cost: [number]

### With Integration
- Approach: [optimized approach]
- Token cost: [number]
- Savings: [number] ([percent]%)

### Key Optimizations
1. [optimization 1]
2. [optimization 2]
3. [optimization 3]
```

## Remember

> "Token optimization isn't a separate step—it's how you approach every task."
>
> Make efficiency the default by integrating these patterns into your workflow.

---

**Related**: See SKILL.md for core techniques, and other skill documentation for specific domain guidance.
