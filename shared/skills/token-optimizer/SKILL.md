---
name: token-optimizer
description: Drastically reduce token consumption through strategic patterns - subagent delegation, prompt caching, context minimization, efficient tool use, compression techniques, and avoiding unnecessary file reads. Use for large files, repetitive operations, token budget concerns, context window optimization, or when token efficiency matters.
---

# Token Optimizer

## Purpose

Save up to 99% of token usage through proven optimization patterns including subagent delegation, prompt caching, strategic tool selection, and context-aware workflows.

## When to Use

Automatically apply when:
- Working with large files (>1000 lines)
- Repetitive operations across multiple files
- Token budget approaching limits
- Processing binary/generated content
- Need to analyze large codebases
- Dealing with verbose API responses
- Working with massive JSON/XML files

## Core Optimization Strategies

### 1. Subagent Delegation (90-95% savings)

**Pattern**: Offload context-heavy tasks to subagents that return only results.

**When to delegate:**
- Reading large files (>500 lines)
- Analyzing multiple files
- Processing verbose outputs
- Exploring unfamiliar codebases
- Searching across many files

**Example:**
```typescript
// ❌ BAD: Direct read costs 10k tokens
const content = await read('large-file.json');
const summary = analyzeLargeFile(content);

// ✅ GOOD: Delegate to subagent, costs 200 tokens
const summary = await task({
  description: "Analyze large-file.json",
  prompt: "Read large-file.json and return only: 1) Total records, 2) Key fields, 3) Data issues",
  subagent_type: "general"
});
```

**Savings**: 9,800 tokens (98%)

### 2. Targeted Tool Selection (80-90% savings)

**Pattern**: Use the most specific tool for the job.

**Tool Hierarchy (most to least efficient):**

1. **grep** - Search without reading entire files
   - Use for: Finding specific patterns
   - Tokens: ~10-50 per match
   
2. **glob** - Find files without reading content
   - Use for: Locating files by pattern
   - Tokens: ~5-20 per file path
   
3. **bash with head/tail** - Read file sections
   - Use for: Checking file starts/ends
   - Tokens: Only lines requested
   
4. **read with offset/limit** - Paginated reading
   - Use for: Large files needing partial access
   - Tokens: Only requested range
   
5. **read** - Full file reading (LAST RESORT)
   - Use for: Small files (<100 lines) only
   - Tokens: Entire file content

**Examples:**

```bash
# ❌ BAD: Read entire 10k line file (50k tokens)
read package-lock.json

# ✅ GOOD: Grep for specific dependency (50 tokens)
grep "react" package-lock.json --context 2

# ❌ BAD: Read all files to find imports (200k tokens)
find . -name "*.ts" -exec cat {} \;

# ✅ GOOD: Grep across files (500 tokens)
grep -r "import.*Component" src/ --include="*.ts"

# ❌ BAD: Read entire log file (100k tokens)
read server.log

# ✅ GOOD: Check recent entries (100 tokens)
bash: tail -n 20 server.log
```

### 3. Prompt Caching (50-90% savings)

**Pattern**: Structure work to maximize cache hits.

**Cache-friendly patterns:**

```typescript
// ✅ Keep system context stable
// Claude caches: system prompt, recent messages, tool results

// Batch similar operations together
async function processFiles(files: string[]) {
  // All files processed in same context = better caching
  for (const file of files) {
    await processOne(file);
  }
}

// ❌ Context-switching destroys cache
async function processSeparately(files: string[]) {
  for (const file of files) {
    // Each iteration might break cache
    await unrelatedOperation();
    await processOne(file);
  }
}
```

**Savings**: 50-90% on repeated similar operations

### 4. Context Minimization (70-85% savings)

**Pattern**: Keep only essential context in conversation.

**Strategies:**

```typescript
// ✅ Reference by location, not content
"Fix the error in src/utils.ts:42"

// ❌ Include full file in prompt
"Here's the entire utils.ts file:\n[10,000 lines]"

// ✅ Use file markers for precision
"Update the handleSubmit function (line 156-180)"

// ❌ Paste large code blocks
"Here's the component:\n[500 lines of JSX]"

// ✅ Summarize, don't duplicate
"Based on the error in the previous response..."

// ❌ Repeat full error messages
"Here's the error again:\n[Stack trace]\nAnd here's the code:\n[File contents]"
```

### 5. Compression Techniques (60-80% savings)

**Pattern**: Convey information efficiently.

**Before (verbose):**
```
I need you to read the file located at src/components/UserProfile.tsx
and then analyze the TypeScript code to identify any potential issues
with the component's implementation, including but not limited to
type safety concerns, React best practices, and performance issues.
```

**After (compressed):**
```
Review src/components/UserProfile.tsx for: type safety, React patterns, performance
```

**Token savings**: 85%

**Compression rules:**
- Remove filler words: "I need you to", "please", "could you"
- Use lists instead of prose
- Reference files by path, not content
- Use abbreviations when clear
- State requirements, not explanations

### 6. Strategic File Access (95% savings)

**Pattern**: Never read files you don't need to modify.

**Decision tree:**

```
Need to work with a file?
├─ Just need to know it exists?
│  └─ Use: glob or bash ls
├─ Need specific content?
│  └─ Use: grep with pattern
├─ Need file structure?
│  └─ Use: bash head -n 20
├─ Need to modify?
│  ├─ Small file (<100 lines)?
│  │  └─ Use: read then edit
│  └─ Large file (>100 lines)?
│     └─ Use: grep to find location, then edit with precise oldString
```

**Example workflow:**

```typescript
// Task: Add error handling to login function

// ❌ WASTEFUL: 50k tokens
const fileContent = await read('src/auth/handlers.ts'); // 10k tokens
// Read entire 2000 line file
// Modify one function
// Write back

// ✅ EFFICIENT: 500 tokens
// 1. Find the function
const location = await grep('function login', 'src/auth/handlers.ts');
// 2. Read only that section
const section = await read('src/auth/handlers.ts', { 
  offset: location.line - 5,
  limit: 30 
});
// 3. Edit precisely
await edit({
  filePath: 'src/auth/handlers.ts',
  oldString: 'function login(credentials) {\n  return api.post',
  newString: 'function login(credentials) {\n  try {\n    return api.post'
});
```

### 7. Batch Operations (80-90% savings)

**Pattern**: Combine multiple operations into single tool calls.

```typescript
// ❌ WASTEFUL: Multiple round trips
await bash('cd project && npm test');
// Wait for response...
await bash('cd project && npm run lint');
// Wait for response...
await bash('cd project && npm run build');
// Total: 3 tool calls, 3 context loads

// ✅ EFFICIENT: Single command
await bash('cd project && npm test && npm run lint && npm run build');
// Total: 1 tool call, 1 context load

// ✅ EFFICIENT: Parallel for independent tasks
await Promise.all([
  bash('npm test'),
  bash('npm run lint'),
  bash('npm run type-check')
]);
```

### 8. Avoid Common Token Traps

**Trap 1: Reading generated files**
```bash
# ❌ NEVER read these (100k+ tokens each):
- package-lock.json
- yarn.lock
- node_modules/**/*
- dist/**/*
- build/**/*
- .next/**/*
- coverage/**/*
- *.min.js
- *.bundle.js
```

**Trap 2: Recursive file operations**
```bash
# ❌ BAD: Read entire codebase
find . -name "*.ts" -exec cat {} \;

# ✅ GOOD: Target specific files
grep -r "import.*Redis" src/services/
```

**Trap 3: Verbose tool outputs**
```bash
# ❌ BAD: Full npm install output (50k tokens)
npm install

# ✅ GOOD: Suppress unnecessary output
npm install --silent --no-progress
```

## Token Budget Guidelines

### File Size Thresholds

| Lines | Tokens (approx) | Strategy |
|-------|-----------------|----------|
| <50 | <500 | Read directly |
| 50-200 | 500-2k | Read with caution |
| 200-500 | 2k-5k | Use offset/limit or grep first |
| 500-1000 | 5k-10k | Delegate to subagent |
| >1000 | >10k | NEVER read directly, always delegate |

### Operation Cost Estimates

| Operation | Token Cost | Alternative |
|-----------|------------|-------------|
| Read 1000-line file | ~10k | grep + targeted read (100) |
| Read package-lock.json | ~50k | grep for dependency (50) |
| ls -la node_modules | ~20k | glob specific package (10) |
| Full test output | ~5k | grep for failures (100) |
| Git diff (large) | ~15k | git diff --stat (200) |

## Implementation Checklist

Before any operation, ask:

- [ ] Can I use grep instead of read?
- [ ] Can I use glob instead of ls?
- [ ] Can I delegate this to a subagent?
- [ ] Can I use bash with head/tail instead of read?
- [ ] Do I need the full output or just a summary?
- [ ] Can I batch multiple operations?
- [ ] Will this file be >500 lines? (if yes, DELEGATE)
- [ ] Is this a generated/binary file? (if yes, AVOID)
- [ ] Can I reference by location instead of pasting content?
- [ ] Can I compress my prompt?

## Real-World Examples

### Example 1: Debug Large Log File

**Naive approach: 100k tokens**
```typescript
const logs = await read('server.log'); // 100k tokens
// Analyze entire log in context
```

**Optimized: 200 tokens**
```typescript
// Find errors first
const errors = await bash('grep ERROR server.log | tail -n 10');
// Only analyze relevant 10 lines
```

### Example 2: Update Multiple Files

**Naive approach: 50k tokens**
```typescript
const files = ['a.ts', 'b.ts', 'c.ts'];
for (const file of files) {
  const content = await read(file); // 5k each = 15k
  await edit(file, ...); // 5k each = 15k
}
// Total: 30k in reads + 20k in overhead
```

**Optimized: 2k tokens**
```typescript
// Find exact locations first
const locations = await grep('oldPattern', '*.ts');
// Edit each file precisely without reading
for (const loc of locations) {
  await edit({
    filePath: loc.file,
    oldString: 'oldPattern',
    newString: 'newPattern'
  });
}
```

### Example 3: Analyze Codebase Structure

**Naive approach: 500k tokens**
```typescript
// Read every file to understand structure
const allFiles = await glob('src/**/*.ts');
for (const file of allFiles) {
  const content = await read(file); // 10k per file × 50 files
}
```

**Optimized: 1k tokens**
```typescript
// Delegate to subagent
const structure = await task({
  description: "Analyze codebase structure",
  prompt: `Analyze src/ structure and return only:
1. Main directories and their purpose
2. Key entry points
3. External dependencies (from package.json)
Do not return file contents.`,
  subagent_type: "explore"
});
```

## Quick Reference Commands

### Finding Information
```bash
# Find files by name
glob "**/*.test.ts"

# Search for pattern
grep "TODO" src/ --include="*.ts"

# Check file start
bash: head -n 20 README.md

# Check file end
bash: tail -n 20 server.log

# Count lines
bash: wc -l src/app.ts
```

### Efficient Editing
```bash
# Find then edit (don't read entire file)
grep "function oldName" src/utils.ts
edit src/utils.ts "function oldName(" "function newName("

# Multiple edits
edit src/utils.ts "oldValue1" "newValue1"
edit src/utils.ts "oldValue2" "newValue2"
```

## Measuring Success

Track your token optimization:

**Before optimization:**
```
Total tokens used: 150,000
- File reads: 120,000 (80%)
- Tool operations: 20,000 (13%)
- Prompts: 10,000 (7%)
```

**After optimization:**
```
Total tokens used: 15,000 (90% reduction)
- File reads: 5,000 (33%)
- Tool operations: 8,000 (53%)
- Prompts: 2,000 (13%)
```

## Emergency Token Saving

If context is full and you must complete a task:

1. **Delegate immediately**: Move all remaining work to subagent
2. **Compress ruthlessly**: Remove all unnecessary context
3. **Batch everything**: Combine all operations into single commands
4. **Avoid reads**: Use grep/glob exclusively
5. **Summarize, don't repeat**: Reference previous work by location

## Integration with Other Skills

This skill enhances:
- **systematic-debugging**: Use grep to find errors, not full reads
- **code-review**: Delegate file analysis to subagents
- **refactoring**: Use targeted edits, not full rewrites
- **testing**: Grep for test failures, don't read full output

---

**Token Savings Potential**: 90-99% when applied consistently
**Most Impactful Pattern**: Subagent delegation for large files
**Easiest Win**: Use grep instead of read for searches

Remember: Every token saved is compute saved. Make efficiency the default.
