# Token Optimization Case Studies

## Real-World Examples with Measurements

### Case Study 1: Debug Production Error

**Scenario**: Application crashing in production, need to analyze logs.

#### Before Optimization

```typescript
// Read entire log file
const logs = await read('production.log');
// File: 50,000 lines
// Cost: 500,000 tokens

// Analyze in main context
const errors = findErrors(logs);
const rootCause = analyzeRootCause(errors);
```

**Token breakdown:**
- Read operation: 500,000 tokens
- Analysis in context: 50,000 tokens
- **Total: 550,000 tokens**

#### After Optimization

```bash
# Find recent errors only
grep "ERROR\|FATAL" production.log | tail -n 50
# Cost: 500 tokens

# If root cause unclear, delegate deeper analysis
await task({
  description: "Analyze error pattern",
  prompt: "grep ERROR production.log, identify pattern, return: 1) Error type 2) First occurrence 3) Frequency",
  subagent_type: "general"
});
# Cost: 2,000 tokens
```

**Token breakdown:**
- Grep operation: 500 tokens
- Subagent analysis: 2,000 tokens
- **Total: 2,500 tokens**

**Savings: 547,500 tokens (99.5%)**

---

### Case Study 2: Add Feature Across Multiple Files

**Scenario**: Add error handling to 10 service files.

#### Before Optimization

```typescript
// Read each file
for (const file of serviceFiles) {
  const content = await read(file);
  // Average 500 lines per file
  // 5,000 tokens × 10 = 50,000 tokens
  
  // Analyze and modify
  const modified = addErrorHandling(content);
  await write(file, modified);
  // 5,000 tokens × 10 = 50,000 tokens
}
```

**Token breakdown:**
- Read operations: 50,000 tokens
- Write operations: 50,000 tokens
- Context overhead: 20,000 tokens
- **Total: 120,000 tokens**

#### After Optimization

```typescript
// Find all service files
const files = await glob('src/services/*.ts');
// Cost: 100 tokens

// Find exact locations where error handling needed
const locations = await grep('async function.*{', 'src/services/*.ts');
// Cost: 500 tokens

// Edit each file precisely without reading
for (const loc of locations) {
  await edit({
    filePath: loc.file,
    oldString: `async function ${loc.functionName}() {`,
    newString: `async function ${loc.functionName}() {\n  try {`
  });
  // 200 tokens × 10 = 2,000 tokens
}
```

**Token breakdown:**
- Glob operation: 100 tokens
- Grep operation: 500 tokens
- Edit operations: 2,000 tokens
- **Total: 2,600 tokens**

**Savings: 117,400 tokens (97.8%)**

---

### Case Study 3: Understand Unfamiliar Codebase

**Scenario**: New repository, need to understand structure before contributing.

#### Before Optimization

```typescript
// Read main files to understand architecture
const files = await glob('src/**/*.ts');
// 50 files found

for (const file of files) {
  const content = await read(file);
  // Average 300 lines per file
  // 3,000 tokens × 50 = 150,000 tokens
}

// Analyze architecture in main context
const architecture = analyzeArchitecture(allFiles);
```

**Token breakdown:**
- Read operations: 150,000 tokens
- Architecture analysis: 30,000 tokens
- **Total: 180,000 tokens**

#### After Optimization

```typescript
// Delegate exploration to subagent
const overview = await task({
  description: "Codebase structure analysis",
  prompt: `Analyze src/ and return ONLY:
1. Directory structure (tree view)
2. Main entry points (3-5 files)
3. Key dependencies (from package.json)
4. Tech stack (framework, database, etc.)

DO NOT return file contents or detailed code.`,
  subagent_type: "explore"
});
// Subagent uses 150,000 tokens in its context
// Returns 2,000 token summary to main context
```

**Token breakdown:**
- Subagent summary: 2,000 tokens
- **Total: 2,000 tokens (in main context)**

**Main context savings: 178,000 tokens (98.9%)**

---

### Case Study 4: Find and Fix Security Vulnerability

**Scenario**: SQL injection vulnerability reported, need to find and fix all instances.

#### Before Optimization

```typescript
// Read all database query files
const dbFiles = await glob('src/**/*db*.ts');
// 20 files

for (const file of dbFiles) {
  const content = await read(file);
  // Average 400 lines per file
  // 4,000 tokens × 20 = 80,000 tokens
  
  // Analyze for SQL injection
  const vulnerabilities = findSQLInjection(content);
}
```

**Token breakdown:**
- Read operations: 80,000 tokens
- Security analysis: 20,000 tokens
- **Total: 100,000 tokens**

#### After Optimization

```bash
# Find all raw SQL queries
grep -r "db.query\|db.execute" src/ --include="*db*.ts" -n
# Cost: 500 tokens

# Find unsanitized inputs
grep -r "query.*\${" src/ --include="*db*.ts" -n
# Cost: 300 tokens

# Edit each vulnerable instance precisely
edit({
  filePath: 'src/users/db.ts',
  oldString: 'db.query(`SELECT * FROM users WHERE id = ${userId}`)',
  newString: 'db.query("SELECT * FROM users WHERE id = ?", [userId])'
});
# 500 tokens per fix × 5 fixes = 2,500 tokens
```

**Token breakdown:**
- Grep operations: 800 tokens
- Edit operations: 2,500 tokens
- **Total: 3,300 tokens**

**Savings: 96,700 tokens (96.7%)**

---

### Case Study 5: Update Configuration Across Monorepo

**Scenario**: Update API endpoint in 30 microservices.

#### Before Optimization

```typescript
// Read package.json from each service
const services = await bash('ls packages/');
// 30 services

for (const service of services) {
  const config = await read(`packages/${service}/config.ts`);
  // Average 100 lines per file
  // 1,000 tokens × 30 = 30,000 tokens
  
  const updated = updateConfig(config);
  await write(`packages/${service}/config.ts`, updated);
  // 1,000 tokens × 30 = 30,000 tokens
}
```

**Token breakdown:**
- Read operations: 30,000 tokens
- Write operations: 30,000 tokens
- Context overhead: 10,000 tokens
- **Total: 70,000 tokens**

#### After Optimization

```bash
# Find all config files with old endpoint
grep -r "api.oldendpoint.com" packages/*/config.ts -l
# Cost: 200 tokens

# Replace in all files at once
for file in $(grep -r "api.oldendpoint.com" packages/*/config.ts -l); do
  edit "$file" "api.oldendpoint.com" "api.newendpoint.com"
done
# 150 tokens × 30 = 4,500 tokens
```

**Token breakdown:**
- Grep operation: 200 tokens
- Edit operations: 4,500 tokens
- **Total: 4,700 tokens**

**Savings: 65,300 tokens (93.3%)**

---

### Case Study 6: Generate API Documentation

**Scenario**: Document all API endpoints from controller files.

#### Before Optimization

```typescript
// Read all controller files
const controllers = await glob('src/controllers/*.ts');
// 15 files

const allEndpoints = [];
for (const file of controllers) {
  const content = await read(file);
  // Average 600 lines per file
  // 6,000 tokens × 15 = 90,000 tokens
  
  const endpoints = extractEndpoints(content);
  allEndpoints.push(...endpoints);
}

// Generate documentation in main context
const docs = generateDocs(allEndpoints);
```

**Token breakdown:**
- Read operations: 90,000 tokens
- Documentation generation: 20,000 tokens
- **Total: 110,000 tokens**

#### After Optimization

```typescript
// Delegate to subagent with clear instructions
const docs = await task({
  description: "Extract API documentation",
  prompt: `For each file in src/controllers/*.ts, extract:
1. HTTP method and path
2. Request parameters
3. Response format
4. Authentication required (yes/no)

Return as markdown table. Do not include full code.`,
  subagent_type: "general"
});
// Subagent uses 90,000 tokens in its context
// Returns 3,000 token documentation to main context
```

**Token breakdown:**
- Documentation result: 3,000 tokens
- **Total: 3,000 tokens (in main context)**

**Main context savings: 107,000 tokens (97.3%)**

---

## Pattern Summary

### Common Themes in Successful Optimization

1. **Use grep before read**: Find exactly what you need
2. **Delegate heavy analysis**: Keep main context clean
3. **Edit without reading**: Precise changes don't need full file context
4. **Batch operations**: Combine similar tasks
5. **Extract minimal info**: Return summaries, not full content

### Token Savings by Technique

| Technique | Average Savings | Best Use Case |
|-----------|----------------|---------------|
| Grep instead of read | 95-99% | Searching large files |
| Subagent delegation | 90-98% | Complex analysis tasks |
| Targeted edits | 80-95% | Multi-file updates |
| Batch operations | 70-85% | Repeated similar tasks |
| Output filtering | 90-95% | Command outputs |
| Strategic caching | 50-70% | Repeated operations |

### ROI Analysis

**Investment**: Learning token optimization patterns (1-2 hours)

**Returns**: 
- 90%+ token reduction on average
- Faster task completion
- Reduced context exhaustion
- Lower API costs
- More sustainable workflows

**Break-even**: First large task (typically saves 100,000+ tokens)

---

## Before/After Quick Reference

| Task Type | Before (tokens) | After (tokens) | Savings |
|-----------|-----------------|----------------|---------|
| Debug logs | 550,000 | 2,500 | 99.5% |
| Multi-file refactor | 120,000 | 2,600 | 97.8% |
| Codebase exploration | 180,000 | 2,000 | 98.9% |
| Security audit | 100,000 | 3,300 | 96.7% |
| Config updates | 70,000 | 4,700 | 93.3% |
| API documentation | 110,000 | 3,000 | 97.3% |
| **Average** | **188,333** | **3,017** | **98.4%** |

---

## Key Takeaways

1. **Never read generated files** (package-lock, dist/, node_modules/)
2. **Delegate > 500 line files** to subagents
3. **Grep before read** for searches
4. **Edit without reading** when possible
5. **Batch similar operations** together
6. **Filter outputs** aggressively
7. **Cache repeated operations**
8. **Reference by location**, not content

## Your Turn

Apply these patterns to your next task and measure the difference. The results speak for themselves.

---

**Related**: See SKILL.md for techniques and ANTIPATTERNS.md for what to avoid.
