# Token Usage Measurement and Tracking

## Overview

How to measure, track, and optimize token usage systematically.

## Measurement Tools

### 1. Built-in Token Counting

Most AI platforms provide token usage in API responses:

```typescript
// Example API response structure
{
  "usage": {
    "prompt_tokens": 1500,
    "completion_tokens": 500,
    "total_tokens": 2000
  }
}
```

### 2. Estimating Token Usage

**Rule of thumb:**
- 1 token ≈ 4 characters
- 1 token ≈ 0.75 words (English)
- 1 line of code ≈ 10-15 tokens

**Quick estimates:**

| Content Type | Tokens per Unit |
|--------------|-----------------|
| Short sentence | 10-20 |
| Paragraph | 50-100 |
| Page of text | 400-600 |
| 100 lines of code | 1,000-1,500 |
| 1000 lines of code | 10,000-15,000 |
| package-lock.json | 40,000-60,000 |
| Large bundle.js | 100,000+ |

### 3. File Size to Token Conversion

```bash
# Get approximate token count from file size
wc -c filename.txt | awk '{print $1/4}'

# Count lines and estimate tokens
wc -l filename.ts | awk '{print $1*12}'

# More accurate: use tiktoken (Python)
pip install tiktoken
python -c "import tiktoken; enc = tiktoken.get_encoding('cl100k_base'); print(len(enc.encode(open('file.txt').read())))"
```

## Tracking Token Usage

### Method 1: Session Log

Create a simple log to track each operation:

```bash
# Create tracking file
echo "timestamp,operation,file,tokens,savings" > token-log.csv

# Log each significant operation
echo "$(date +%s),read,package.json,500,0" >> token-log.csv
echo "$(date +%s),grep,package.json,50,450" >> token-log.csv
```

### Method 2: Operation Comparison Table

Track before/after for each optimization:

| Operation | Before | After | Saved | % Reduction |
|-----------|--------|-------|-------|-------------|
| Read large file | 10,000 | 500 | 9,500 | 95% |
| List directory | 5,000 | 100 | 4,900 | 98% |
| Find pattern | 8,000 | 200 | 7,800 | 97.5% |
| **Total** | **23,000** | **800** | **22,200** | **96.5%** |

### Method 3: Task-Level Tracking

Compare entire tasks:

```markdown
## Task: Debug Authentication Issue

### Naive Approach
- Read auth.ts: 5,000 tokens
- Read config.ts: 2,000 tokens
- Read middleware.ts: 3,000 tokens
- Analysis: 2,000 tokens
**Total: 12,000 tokens**

### Optimized Approach
- grep "auth" logs: 100 tokens
- Targeted read auth.ts (lines 45-60): 300 tokens
- Fix edit: 200 tokens
**Total: 600 tokens**

**Savings: 11,400 tokens (95%)**
```

## Benchmarking Common Operations

### Read Operations

```bash
# Benchmark different read strategies
time_tokens() {
  echo "Testing: $1"
  start=$(date +%s%N)
  eval "$2"
  end=$(date +%s%N)
  duration=$((($end - $start) / 1000000))
  echo "Time: ${duration}ms"
}

# Full file read (baseline)
time_tokens "Full read" "cat large-file.ts"

# Grep approach
time_tokens "Grep" "grep 'pattern' large-file.ts"

# Head/tail approach
time_tokens "Head" "head -n 20 large-file.ts"
```

### Search Operations

| Method | Speed | Token Cost | Use Case |
|--------|-------|------------|----------|
| `read` full file | Slow | 10,000 | Last resort |
| `grep` with pattern | Fast | 100 | Find specific content |
| `glob` file paths | Fastest | 50 | Locate files |
| `head/tail` | Fast | 200 | Check file start/end |

## Cost Analysis

### Per-Operation Costs

**High-cost operations** (avoid):
```
read package-lock.json:     50,000 tokens   $0.15
read dist/bundle.js:       100,000 tokens   $0.30
ls -la node_modules/:       30,000 tokens   $0.09
read all test output:       20,000 tokens   $0.06
```

**Low-cost operations** (prefer):
```
grep in package-lock:           50 tokens   $0.0002
glob node_modules pattern:     100 tokens   $0.0003
grep test failures:            200 tokens   $0.0006
head -n 20 bundle.js:          300 tokens   $0.0009
```

**Cost per token**: ~$0.003 per 1K tokens (varies by model)

### Monthly Cost Comparison

**Before optimization:**
```
Average task: 50,000 tokens
Tasks per day: 20
Monthly: 50,000 × 20 × 30 = 30M tokens
Cost: $90/month
```

**After optimization:**
```
Average task: 5,000 tokens
Tasks per day: 20
Monthly: 5,000 × 20 × 30 = 3M tokens
Cost: $9/month
```

**Savings: $81/month (90%)**

## Optimization Metrics

### Key Performance Indicators

1. **Token Efficiency Ratio (TER)**
   ```
   TER = Output Value / Tokens Used
   
   Example:
   - Found bug using 500 tokens → TER = High
   - Found same bug using 50,000 tokens → TER = Low
   ```

2. **Waste Ratio**
   ```
   Waste = Unnecessary Tokens / Total Tokens
   
   Example:
   - Read 10k tokens, used 500 relevant → 95% waste
   - Grep 50 tokens, all relevant → 0% waste
   ```

3. **Optimization Score**
   ```
   Score = (Baseline Tokens - Optimized Tokens) / Baseline Tokens × 100
   
   Example:
   - Baseline: 20,000 tokens
   - Optimized: 2,000 tokens
   - Score: 90% optimization
   ```

### Target Metrics

| Metric | Target | Excellent | Poor |
|--------|--------|-----------|------|
| Average tokens per task | <5,000 | <2,000 | >20,000 |
| Waste ratio | <10% | <5% | >50% |
| Optimization score | >90% | >95% | <70% |
| Subagent usage rate | >30% | >50% | <10% |

## Real-Time Monitoring

### Dashboard Template

```markdown
## Token Usage Dashboard - [Date]

### Today's Stats
- Tasks completed: 15
- Total tokens: 45,000
- Average per task: 3,000
- Largest task: 8,000 (debug logging issue)
- Smallest task: 200 (config update)

### Optimization Wins
- Used grep instead of read: 12 times (saved 120,000 tokens)
- Delegated to subagent: 3 times (saved 150,000 tokens)
- Batch operations: 5 times (saved 30,000 tokens)

### Total Savings Today
- Would have used: 345,000 tokens (naive approach)
- Actually used: 45,000 tokens (optimized)
- Saved: 300,000 tokens (87% reduction)

### Cost Impact
- Naive cost: $1.04
- Actual cost: $0.14
- Saved: $0.90
```

## Improvement Tracking

### Weekly Review Template

```markdown
# Token Optimization Review - Week [N]

## Summary
- Total tasks: 100
- Total tokens used: 300,000
- Average per task: 3,000
- Improvement vs. last week: +5%

## Best Practices Adopted
- ✅ Always grep before read (95% compliance)
- ✅ Delegate files >500 lines (88% compliance)
- ✅ Use glob for file finding (92% compliance)
- ⚠️  Batch operations (65% compliance - improve)

## Biggest Waste
- Read package-lock.json twice: 100,000 tokens wasted
- **Action**: Add to anti-pattern checklist

## Biggest Win
- Delegated codebase analysis: saved 180,000 tokens
- **Action**: Document pattern for team

## Next Week Goals
- Increase batch operation usage to 80%
- Reduce average tokens per task to 2,500
- Zero package-lock.json reads
```

## Automated Tracking Script

```bash
#!/bin/bash
# track-tokens.sh - Log token usage

LOGFILE="token-usage.log"

log_operation() {
  local operation=$1
  local tokens=$2
  local saved=${3:-0}
  
  echo "$(date +%Y-%m-%d\ %H:%M:%S) | $operation | tokens: $tokens | saved: $saved" >> $LOGFILE
}

# Usage examples
log_operation "grep package.json" 50 450
log_operation "subagent analysis" 2000 98000
log_operation "batch edit" 1500 8500

# Generate daily summary
generate_summary() {
  echo "=== Daily Summary $(date +%Y-%m-%d) ==="
  awk -F'|' -v date="$(date +%Y-%m-%d)" '
    $1 ~ date {
      total += $3
      saved += $4
      count++
    }
    END {
      print "Tasks: " count
      print "Total tokens: " total
      print "Total saved: " saved
      print "Average per task: " total/count
      print "Efficiency: " (saved/(total+saved)*100) "%"
    }
  ' $LOGFILE
}
```

## Comparison Tools

### Before/After Analysis

```bash
# Calculate token difference
calculate_savings() {
  local before=$1
  local after=$2
  local saved=$((before - after))
  local percent=$((saved * 100 / before))
  
  echo "Before: $before tokens"
  echo "After: $after tokens"
  echo "Saved: $saved tokens ($percent%)"
}

# Example
calculate_savings 50000 2500
# Output:
# Before: 50000 tokens
# After: 2500 tokens
# Saved: 47500 tokens (95%)
```

## Success Stories Template

Document your optimization wins:

```markdown
## Optimization Success: [Task Name]

**Date**: [Date]
**Task**: [Brief description]

### Baseline Approach
- Method: [How it was done]
- Operations: [List operations]
- Token cost: [Number] tokens

### Optimized Approach
- Method: [How it was optimized]
- Operations: [List operations]
- Token cost: [Number] tokens

### Results
- Saved: [Number] tokens ([Percent]% reduction)
- Time saved: [Estimate]
- Lessons learned: [Key insights]

### Reusable Pattern
[Describe pattern for future use]
```

## Integration with Workflows

### Git Commit Message Tracking

```bash
# Add token stats to commit messages
git commit -m "Fix auth bug

Token usage:
- grep: 100 tokens
- edit: 200 tokens
- Total: 300 tokens (vs 12,000 naive)
- Saved: 97.5%"
```

### PR Description Template

```markdown
## Token Efficiency Report

This PR demonstrates token-efficient development:

- Used grep for searches: ✅
- Delegated large file analysis: ✅
- Batch operations: ✅
- No unnecessary file reads: ✅

**Estimated tokens saved**: 150,000
```

## Advanced Metrics

### Token Velocity

```
Tokens per feature = Total Tokens / Features Delivered

Example:
- Sprint: 500,000 tokens used
- Features: 10 delivered
- Velocity: 50,000 tokens/feature

Goal: Reduce velocity while maintaining quality
```

### Efficiency Trend

```python
# Track trend over time
import matplotlib.pyplot as plt

weeks = [1, 2, 3, 4]
tokens = [50000, 30000, 15000, 8000]

plt.plot(weeks, tokens)
plt.title('Token Usage Reduction')
plt.xlabel('Week')
plt.ylabel('Average Tokens per Task')
plt.show()
```

## Remember

> "What gets measured gets optimized."
>
> Track your token usage to make continuous improvements.

---

**Related**: See SKILL.md for techniques, ANTIPATTERNS.md for what to avoid, and CASE_STUDIES.md for examples.
