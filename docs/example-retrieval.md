# Example RAG Retrieval and Citation

The following is an illustrative example from the included synthetic corpus. Retrieval scores and top-K order can vary with the installed embedding/model versions; this file demonstrates the metadata and citation contract, not a fixed ranking guarantee.

## Example chunk metadata

| Field | BFP-specific procedure chunk | Global alarm-philosophy chunk |
|---|---|---|
| `source` | `bfp-101-operating-procedure.md` | `alarm-philosophy.md` |
| `section` | `chunk-2` | `chunk-2` |
| `document_type` | `operating_procedure` | `alarm_philosophy` |
| `asset_id` | `BFP-101` | `GLOBAL` |

## Example retrieved passages

**`bfp-101-operating-procedure.md` · `chunk-2` · BFP-101**

> Before changing operating conditions, confirm the pump is in the approved operating lineup and compare suction and discharge pressure with the current site operating limits. Verify that the suction source is available, suction isolation valves are in their required positions, and the suction strainer differential pressure is within the approved limit. Do not infer a safe setpoint from alarm history.

**`alarm-philosophy.md` · `chunk-2` · GLOBAL**

> Alarms communicate abnormal conditions requiring operator awareness or action. Priority should reflect consequence, response time, and operator action. Repeated alarms should be investigated for process causes, instrument faults, configuration issues, and poor alarm design. Alarm count alone does not establish risk.

## Example citation objects

```json
[
  {
    "source": "bfp-101-operating-procedure.md",
    "section": "chunk-2",
    "document_type": "operating_procedure",
    "asset_id": "BFP-101",
    "score": 0.72,
    "excerpt": "Compare suction and discharge pressure with the current site operating limits..."
  },
  {
    "source": "alarm-philosophy.md",
    "section": "chunk-2",
    "document_type": "alarm_philosophy",
    "asset_id": "GLOBAL",
    "score": 0.66,
    "excerpt": "Repeated alarms should be investigated for process causes, instrument faults..."
  }
]
```

Scores/excerpts above are example values. The actual response returns the retrieved text, score and metadata from ChromaDB.
