# Token Optimization Anti-Patterns

## Overview

Common mistakes that waste tokens and how to fix them.

## Critical Anti-Patterns

### 1. The "Read Everything" Anti-Pattern

**Problem**: Reading entire files to find one piece of information.

```typescript
// ❌ ANTI-PATTERN: 50,000 tokens
const packageLock = await read('package-lock.json');
const reactVersion = findReactVersion(packageLock);

// ✅ SOLUTION: 50 tokens
const result = await grep('"react":', 'package-lock.json', { limit: 5 });
```

**Cost**: 49,950 tokens wasted (99.9% waste)

### 2. The "Context Dumping" Anti-Pattern

**Problem**: Pasting large amounts of context into prompts.

```typescript
// ❌ ANTI-PATTERN: User pastes entire file in chat
User: "Here's my 1000-line component: [paste]
Can you find the bug?"

// ✅ SOLUTION: Reference by location
User: "Component at src/UserProfile.tsx has a bug around line 456.
The handleSubmit function isn't validating email."
```

**Cost**: 15,000+ tokens wasted

### 3. The "Repeated Reading" Anti-Pattern

**Problem**: Reading the same file multiple times.

```typescript
// ❌ ANTI-PATTERN: 30,000 tokens
const config1 = await read('config.ts'); // 10k tokens
// ... do something ...
const config2 = await read('config.ts'); // 10k tokens (read again!)
// ... do something else ...
const config3 = await read('config.ts'); // 10k tokens (read again!)

// ✅ SOLUTION: 10,000 tokens
const config = await read('config.ts'); // Read once
// Use config variable throughout
```

**Cost**: 20,000 tokens wasted (66% waste)

### 4. The "Full Directory Listing" Anti-Pattern

**Problem**: Using ls -la on large directories.

```bash
# ❌ ANTI-PATTERN: 50,000 tokens
ls -la node_modules/

# ✅ SOLUTION: 100 tokens
glob "node_modules/@types/*"  # Find specific packages
```

**Cost**: 49,900 tokens wasted

### 5. The "Verbose Command Output" Anti-Pattern

**Problem**: Not suppressing unnecessary command output.

```bash
# ❌ ANTI-PATTERN: 10,000 tokens
npm install
# Shows entire dependency tree, warnings, etc.

# ✅ SOLUTION: 100 tokens
npm install --silent --no-progress 2>&1 | grep -i error
# Only show errors if any
```

**Cost**: 9,900 tokens wasted

### 6. The "Binary File Reading" Anti-Pattern

**Problem**: Attempting to read non-text files.

```typescript
// ❌ ANTI-PATTERN: 100,000+ tokens of garbage
const image = await read('logo.png');
const pdf = await read('documentation.pdf');
const video = await read('demo.mp4');

// ✅ SOLUTION: Don't read binary files
// Use file metadata instead
const stats = await bash('file logo.png');
const size = await bash('du -h logo.png');
```

**Cost**: 100,000+ tokens wasted

### 7. The "Recursive Search Without Limits" Anti-Pattern

**Problem**: Searching entire codebase without constraints.

```bash
# ❌ ANTI-PATTERN: 200,000 tokens
find . -type f -exec cat {} \;

# ✅ SOLUTION: 500 tokens
grep -r "searchTerm" src/ --include="*.ts" | head -n 20
```

**Cost**: 199,500 tokens wasted

### 8. The "Full Test Output" Anti-Pattern

**Problem**: Reading complete test suite output.

```bash
# ❌ ANTI-PATTERN: 20,000 tokens
npm test
# Returns all passing tests, coverage details, etc.

# ✅ SOLUTION: 200 tokens
npm test 2>&1 | grep -E "(FAIL|Error|✗)" || echo "All tests passed"
# Only show failures
```

**Cost**: 19,800 tokens wasted

### 9. The "JSON Pretty-Print" Anti-Pattern

**Problem**: Reading massive formatted JSON.

```typescript
// ❌ ANTI-PATTERN: 50,000 tokens
const data = await read('api-response.json');
// Huge pretty-printed JSON with whitespace

// ✅ SOLUTION: 500 tokens
// Query specific fields with jq
const result = await bash('jq ".users[].email" api-response.json | head -n 10');
```

**Cost**: 49,500 tokens wasted

### 10. The "No Subagent Delegation" Anti-Pattern

**Problem**: Analyzing large files in main context.

```typescript
// ❌ ANTI-PATTERN: 100,000 tokens in main context
const largeFile = await read('massive-dataset.json');
// Analyze in current context
const summary = analyzeData(largeFile);

// ✅ SOLUTION: 1,000 tokens
const summary = await task({
  description: "Analyze dataset",
  prompt: "Read massive-dataset.json and return only: record count, key fields, data quality issues",
  subagent_type: "general",
  background: false
});
// Subagent loads 100k tokens in its context
// Main context only receives 1k token summary
```

**Cost**: 99,000 tokens wasted in main context

## Pattern Recognition

### How to Identify Anti-Patterns

**Red flags in your workflow:**

1. **File size check**: "Should I read this file?"
   - If >500 lines → DELEGATE or use grep
   - If generated (package-lock, dist/) → NEVER read

2. **Repetition check**: "Have I accessed this before?"
   - If yes → Save result, don't re-fetch

3. **Necessity check**: "Do I need ALL this data?"
   - If no → Use grep/jq to extract only what's needed

4. **Format check**: "Is this human-readable?"
   - If binary → Don't read, use metadata tools

5. **Output check**: "Do I need all this output?"
   - If no → Filter/grep/limit the output

## Recovery Strategies

### If You've Already Made the Mistake

**Scenario**: You've read a huge file and context is nearly full.

**Recovery**:
```typescript
// 1. Acknowledge the waste
"I see I've consumed excessive tokens by reading large-file.json directly."

// 2. Delegate continuation to subagent
await task({
  description: "Complete analysis efficiently",
  prompt: "Continue the task from here: [brief summary]. Use grep and targeted reads only.",
  subagent_type: "general"
});

// 3. Exit current context gracefully
"Task delegated to subagent for token efficiency."
```

## Prevention Checklist

Before any file operation:

- [ ] Is this file >100 lines? → Consider grep first
- [ ] Is this file >500 lines? → MUST delegate to subagent
- [ ] Is this a generated file? → Find alternative (don't read)
- [ ] Can I use grep instead of read?
- [ ] Can I use glob instead of ls?
- [ ] Can I use jq/awk to extract only what I need?
- [ ] Have I already read this file in this conversation?
- [ ] Will the output be >1000 tokens?
- [ ] Can I suppress verbose output?
- [ ] Is there a more targeted tool for this job?

## Cost Comparison Table

| Anti-Pattern | Token Cost | Optimized Approach | Token Cost | Savings |
|--------------|------------|-------------------|------------|---------|
| Read package-lock.json | 50,000 | grep dependency | 50 | 99.9% |
| ls -la node_modules/ | 30,000 | glob pattern | 100 | 99.7% |
| Read all test output | 20,000 | grep failures | 200 | 99.0% |
| Read 1000-line file | 10,000 | grep + targeted edit | 500 | 95.0% |
| Recursive find + cat | 200,000 | grep with limits | 1,000 | 99.5% |
| Full npm install output | 10,000 | --silent flag | 100 | 99.0% |
| Read binary file | 100,000 | file metadata | 50 | 99.95% |
| Analyze large JSON | 50,000 | jq query | 200 | 99.6% |
| Multiple reads of same file | 30,000 | Read once, reuse | 10,000 | 66.7% |
| Read all files in directory | 100,000 | Target specific files | 5,000 | 95.0% |

## Worst Offenders

**Top 5 token-wasting operations:**

1. **Reading package-lock.json**: 50k tokens (use grep instead)
2. **ls -la node_modules/**: 30k tokens (use glob instead)
3. **Reading dist/bundle.js**: 100k tokens (NEVER read built files)
4. **Full test suite output**: 20k tokens (grep for failures only)
5. **Reading large API responses**: 50k tokens (use jq to extract fields)

## Success Metrics

**Before applying anti-pattern awareness:**
- Average tokens per task: 50,000
- Context exhaustion: Frequent
- Subagent delegation: Rare

**After applying anti-pattern awareness:**
- Average tokens per task: 5,000
- Context exhaustion: Rare
- Subagent delegation: Strategic

**Net improvement**: 90% token reduction

## Remember

> "The best token saved is the one never spent."
> 
> Before reading any file, ask: "Can I avoid reading this entirely?"

---

**Related**: See SKILL.md for optimization strategies and CASE_STUDIES.md for real examples.
