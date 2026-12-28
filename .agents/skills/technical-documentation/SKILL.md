---
name: technical-documentation
description: >-
  Guides research documentation, structured experiment logs, technical reports,
  and evidence-based conclusions for MibroX1-Lab. Use this skill when writing
  lab notes, documenting firmware or BLE findings, logging experiments, or
  summarizing research conclusions.
---

# Technical Documentation

Use this skill to produce clear, reproducible, evidence-based research documentation, experiment logs, and technical reports for MibroX1-Lab.

## Safety & Epistemic Guardrails

- **Distinguish confirmed findings from hypotheses**: Never present an assumption, heuristic, or unverified inference as established fact. Every technical claim must be explicitly tagged:
  - `[CONFIRMED]` — directly supported by reproducible local evidence (hex bytes, hash, capture frame, measurement) or an authoritative primary source (official datasheet, Bluetooth SIG spec).
  - `[HYPOTHESIS]` — plausible interpretation consistent with partial evidence, requiring further verification.
  - `[OPEN QUESTION]` — unresolved unknown with no verified answer yet.
- **Never fabricate Mibro X1 specifications**: If a hardware or firmware detail is unknown, state explicitly that it is unknown rather than filling gaps from similar devices.
- **Document safety constraints**: Any procedure involving hardware, BLE, or firmware must state non-destructive scope, immutability of original firmware, no undocumented BLE writes, and no unapproved flashing.

## Practical Workflow

### 1. Research Documentation
1. Organize documents by topic (firmware, BLE, hardware, reverse engineering) with clear titles, date, and scope.
2. Link every claim to its supporting artifact (relative file path, offset range, packet frame number, photo reference, or datasheet citation).
3. Maintain a living **Findings & Hypotheses Register** so promoted or refuted hypotheses keep an audit trail.

### 2. Experiment Logs
Record each experiment in a repeatable structure:
- **Metadata**: Date/time, author/agent, objective, target artifact path, exact `SHA-256` hash, OS/tool versions.
- **Safety Pre-Checks**: Confirmation that original firmware is immutable and operations are non-destructive/read-only.
- **Method / Commands**: Exact commands, script invocations, or capture filters used.
- **Raw Observations**: Uninterpreted outputs (hashes, offsets, hex snippets, frame numbers, measurements).
- **Interpretation**: Clearly labeled `[CONFIRMED]` findings vs `[HYPOTHESIS]` items.
- **Next Steps**: Concrete, safe verification actions to test open hypotheses.

### 3. Technical Reports
1. **Executive Summary**: Scope, key `[CONFIRMED]` findings, and key `[OPEN QUESTION]` items (kept separate).
2. **Methodology & Environment**: Tools, versions, input artifact hashes, and constraints.
3. **Detailed Findings**: Tables, hex/offset references, and concise explanations backed by evidence.
4. **Hypotheses & Risks**: Unverified theories, limitations, and safety boundaries.
5. **Reproducibility Appendix**: Commands and scripts needed for another researcher to reproduce every `[CONFIRMED]` claim.

### 4. Evidence-Based Conclusions
1. Audit every sentence in the conclusion: remove or downgrade any claim that lacks a direct evidence link in the body.
2. State explicitly what was **not** tested or remains unknown to prevent over-generalization.
3. Verify all file links, hashes, and offsets match the actual workspace artifacts.

## Verification Checklist

- [ ] Every technical claim is labeled `[CONFIRMED]`, `[HYPOTHESIS]`, or `[OPEN QUESTION]`.
- [ ] All `[CONFIRMED]` claims cite concrete, reproducible evidence (hashes, offsets, frames, or primary datasheets).
- [ ] No Mibro X1 hardware or firmware specifications were fabricated or assumed from unrelated models.
- [ ] Experiment logs include artifact `SHA-256`, tool versions, exact commands, and raw observations.
- [ ] Safety boundaries (immutable firmware, non-destructive ops, no undocumented BLE writes, no unapproved flashing) are respected and stated where relevant.
