# SafeScoreNG Specification (Draft 1.0)

## 1. Introduction
SafeScoreNG is a standardized framework for assessing the reputation of network entities (IP addresses, Domains, URLs). It aggregates signals from multiple threat intelligence providers to produce a normalized, comparable, and actionable reputation score.

## 2. Data Model

### 2.1. Score Scale
All scores within SafeScoreNG are normalized to an integer scale of **0 to 100**.
- **0**: Confirmed Malicious / Critical Threat
- **100**: Confirmed Safe / High Reputation

### 2.2. Categorization
Scores are mapped to semantic categories:

| Score Range | Category | Description |
|---|---|---|
| 90 - 100 | **SAFE** | High confidence in safety. No malicious indicators. |
| 70 - 89 | **LOW_RISK** | Generally safe, but may have minor issues or low reputation. |
| 50 - 69 | **MODERATE_RISK** | Suspicious indicators or insufficient history. Caution advised. |
| 0 - 49 | **HIGH_RISK** | Confirmed malicious activity or poor reputation. Block recommended. |

### 2.3. JSON Structure
The standard output format for a SafeScoreNG report is as follows:

```json
{
  "target": "example.com",
  "timestamp": "2023-10-27T10:00:00Z",
  "composite_score": 85,
  "composite_category": "LOW_RISK",
  "providers": [
    {
      "name": "GoogleSafeBrowsing",
      "raw_data": { ... },
      "normalized_score": 100,
      "category": "SAFE",
      "status": "active"
    },
    {
      "name": "URLhaus",
      "raw_data": { ... },
      "normalized_score": 0,
      "category": "HIGH_RISK",
      "status": "active"
    }
  ]
}
```

## 3. Normalization Logic

### 3.1. Google Safe Browsing
- **Input**: Threat Matches (Malware, Social Engineering, Unwanted Software).
- **Normalization**:
    - No matches found: **100**
    - Any match found: **0**

### 3.2. URLhaus
- **Input**: URL status and tags.
- **Normalization**:
    - Not listed: **100**
    - Listed (Online): **0**
    - Listed (Offline): **20** (Historical threat)

### 3.3. APIVoid
- **Input**: Detection score (0-100, where 100 is bad) or Blacklist count.
- **Normalization**:
    - `Score = 100 - APIVoid_Risk_Score`
    - (e.g., if APIVoid says risk is 10/100, SafeScoreNG is 90).

### 3.4. MXToolbox
- **Input**: Number of blacklists listed on.
- **Normalization**:
    - `Score = max(0, 100 - (Listed_Count * 10))`
    - (e.g., listed on 2 blacklists -> 80. Listed on 10+ -> 0).

### 3.5. Sender Score
- **Input**: Reputation Score (0-100, where 100 is good).
- **Normalization**:
    - `Score = Raw_Sender_Score`

## 4. Composite Scoring Algorithm
The Composite Score is not a simple average. It employs a **"Critical Veto"** system followed by a weighted average.

### 4.1. Critical Veto
If any "Critical Provider" reports a score of **0**, the Composite Score is capped at **10**.
- **Critical Providers**: Google Safe Browsing, URLhaus.

### 4.2. Weighted Average
If no Critical Veto is triggered, the score is calculated as a weighted average:

| Provider | Weight |
|---|---|
| Google Safe Browsing | 30% |
| URLhaus | 30% |
| APIVoid | 20% |
| Sender Score | 10% |
| MXToolbox | 10% |

*Formula*: `Sum(Score * Weight) / Sum(Weights of active providers)`

## 5. Implementation Requirements
- The tool must handle API failures gracefully (omit provider from calculation).
- The tool must support configuration via environment variables.
