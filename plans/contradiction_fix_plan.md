# Legal Contradiction Detection Fix Plan

## Executive Summary

The system has a critical logic error: when the contradiction verdict is UNKNOWN and there's no analysis, it incorrectly concludes "no contradiction." This violates basic logical reasoning.

## Current Problems

### Problem 1: Backend Verdict Logic (rag_engine.py)
- **Location**: Lines 275-288
- **Issue**: Always returns YES or NO, never UNKNOWN
- **Code**:
  ```python
  has_contradiction = len(true_contradictions) > 0
  verdict = "CONTRADICTION EXISTS: YES" if has_contradiction else "CONTRADICTION EXISTS: NO"
  ```
- **Fix**: Add UNKNOWN check when relationship is "unclear" or analysis is empty

### Problem 2: Severity Assignment (rag_engine.py)
- **Location**: Line 266
- **Issue**: Assigns "high" severity to all entries regardless of relationship type
- **Code**:
  ```python
  "severity": "high" if is_contradiction else "none",
  ```
- **Fix**: Only assign severity for confirmed contradictions

### Problem 3: Frontend Hardcoded Fallback (QueryAnalysis.jsx)
- **Location**: Line 171
- **Issue**: Shows hardcoded "no contradiction" message when no recommendation exists
- **Code**:
  ```javascript
  results.recommendation || 'The analyzed cases do not contain doctrinal contradictions.'
  ```
- **Fix**: Check for UNKNOWN verdict and show appropriate message

### Problem 4: Unknown Relationship Display
- **Location**: Frontend table (lines 124-148)
- **Issue**: Shows "unknown" relationship with severity "high" - logically inconsistent
- **Fix**: Only show severity for confirmed contradictions

---

## Fix Implementation Plan

### Fix 1: Update Backend Verdict Logic (rag_engine.py)

Replace lines 274-288 with:

```python
# ── Verdict ───────────────────────────────────────────────────
# Determine if we have enough information to make a determination
has_genuine_contradiction = len(true_contradictions) > 0

# Check if any relationships are "unclear" or "unknown"
has_unclear_relationships = any(
    entry.get("relationship_type") in ["unclear", "unknown", ""] 
    for entry in all_relationships
)

# Check if analysis/narrative is too short (insufficient reasoning)
has_insufficient_analysis = (
    not narrative or 
    len(narrative.strip()) < 50 or
    "no analysis available" in narrative.lower()
)

# Determine verdict based on available information
if has_unclear_relationships or has_insufficient_analysis:
    verdict = "CONTRADICTION EXISTS: UNKNOWN"
    recommendation = (
        "Insufficient information to determine contradiction. "
        "The analysis returned unclear relationships or incomplete reasoning. "
        "Further legal analysis is required."
    )
elif has_genuine_contradiction:
    verdict = "CONTRADICTION EXISTS: YES"
    recommendation = (
        "A genuine doctrinal contradiction was found. Follow the binding precedent "
        "of the higher court to resolve the conflict."
    )
else:
    verdict = "CONTRADICTION EXISTS: NO"
    recommendation = (
        "No contradiction detected. The cases represent contextual application, "
        "interpretational differences, or proportionality balancing of the same "
        "legal principle — not irreconcilable conflicts."
    )
```

### Fix 2: Update Severity Logic (rag_engine.py)

Replace lines 265-266 with:

```python
# Only assign severity for confirmed doctrinal contradictions
"severity": "high" if is_contradiction else (
    "medium" if entry.get("relationship_type") in ["unclear", "unknown"] else "none"
),
```

### Fix 3: Update Frontend Display (QueryAnalysis.jsx)

Update the `renderContradictionCheck` function:

```javascript
const renderContradictionCheck = () => {
  const conflicts = getConflicts()
  const verdict = getVerdict()
  
  // Determine if verdict is UNKNOWN
  const isUnknown = verdict.includes('UNKNOWN')
  
  // Determine if there's an actual contradiction
  const hasConflict = conflicts.length > 0 && conflicts.some(c => c.conflict_type === 'doctrinal_contradiction')

  return (
    <>
      {/* 2. Overall Verdict - Dynamic from API */}
      <div className="mb-6">
        <h4 className="text-md font-semibold text-gray-800 mb-3 border-b pb-2">2. Contradiction Verdict</h4>
        <div className={`p-4 rounded-lg ${isUnknown ? 'bg-gray-50 border border-gray-300' : hasConflict ? 'bg-amber-50 border border-amber-200' : 'bg-green-50 border border-green-200'}`}>
          <div className="flex items-center gap-2 mb-2">
            {isUnknown ? (
              <AlertCircle className="w-6 h-6 text-gray-600" />
            ) : hasConflict ? (
              <AlertCircle className="w-6 h-6 text-amber-600" />
            ) : (
              <CheckCircle className="w-6 h-6 text-green-600" />
            )}
            <span className={`text-lg font-bold ${isUnknown ? 'text-gray-800' : hasConflict ? 'text-amber-800' : 'text-green-800'}`}>
              Contradiction Exists: {verdict}
            </span>
          </div>
          <p className="text-sm text-gray-700">
            {results.recommendation || (isUnknown ? 'Insufficient information to determine contradiction.' : 'Analyzing relationship between cases...')}
          </p>
        </div>
      </div>

      {/* 5. Final Conclusion - Dynamic from API */}
      <div className="mb-4">
        <h4 className="text-md font-semibold text-gray-800 mb-3 border-b pb-2">5. Conclusion</h4>
        <div className={`p-4 rounded-lg ${
          isUnknown 
            ? 'bg-gray-50 border-l-4 border-gray-400' 
            : hasConflict 
              ? 'bg-amber-50 border-l-4 border-amber-500' 
              : 'bg-green-50 border-l-4 border-green-500'
        }`}>
          <p className="text-sm text-gray-800 font-medium">
            {isUnknown 
              ? 'Insufficient information to determine contradiction. Further legal analysis is required.'
              : hasConflict 
                ? `Found ${conflicts.length} relationship(s) between cases. ${results.recommendation || ''}`
                : results.recommendation || 'The analyzed cases do not contain doctrinal contradictions.'}
          </p>
        </div>
      </div>
    </>
  )
}
```

### Fix 4: Add Confidence Score (Optional Enhancement)

Add a confidence score to the response in rag_engine.py:

```python
# Calculate confidence score based on relationship clarity
confidence_factors = []

if has_unclear_relationships:
    confidence_factors.append(0.3)
elif has_insufficient_analysis:
    confidence_factors.append(0.5)
else:
    confidence_factors.append(0.9)

# Add factor for number of relationships analyzed
if len(all_relationships) >= 2:
    confidence_factors.append(0.8)
else:
    confidence_factors.append(0.6)

confidence_score = sum(confidence_factors) / len(confidence_factors)

return {
    # ... existing fields ...
    "confidence_score": round(confidence_score, 2),
}
```

---

## Files to Modify

| File | Changes |
|------|---------|
| `backend/core/rag_engine.py` | Fix verdict logic, severity logic, add UNKNOWN handling |
| `frontend/src/pages/QueryAnalysis.jsx` | Update UI to handle UNKNOWN verdict, fix hardcoded fallback |

---

## Testing Checklist

After implementing fixes, verify:

- [ ] When relationship = "unclear", verdict should be "UNKNOWN"
- [ ] When analysis is empty/short, verdict should be "UNKNOWN"  
- [ ] Severity should be "none" or "medium" for non-contradictions
- [ ] Frontend should show gray styling for UNKNOWN verdict
- [ ] Conclusion should NOT say "no contradiction" when verdict is UNKNOWN
- [ ] Recommendation should say "Insufficient information" when verdict is UNKNOWN
