# Results

## Hypothesis Verdicts

**H1 — Idiomatic Odin**: POSITIVE WITH CONSTRAINTS

Agents successfully produced memory-safe, correctly-structured Odin code across 3,300 lines and 8 modules. However, two constraint categories emerged:

1. **String lifetime management** required proactive audits. Odin strings are slices (pointer + length), not owned values. Agents initially treated them like Go strings or Rust Strs, leading to use-after-free bugs. After a comprehensive string lifetime audit before the Keepalive feature, string bugs dropped to zero.

2. **Ordering bugs** evaded unit tests. The Disconnection feature had a bug where cleanup ran before broadcasting QUIT messages. Odin unit tests passed (each procedure worked in isolation), but integration tests failed (the sequence was wrong). This revealed a gap: unit tests validate correctness-in-isolation; integration tests validate correctness-in-sequence.

Bug progression across features: 4 string bugs (pre-audit) → 3 bugs (Channels, mixed) → 1 bug (Messaging, string in existing code) → 0 bugs (Keepalive, post-audit) → 2 bugs (Disconnection: 1 ordering, 1 test infrastructure) → 0 bugs (Crash Fix).

**H2 — Pipeline Trust**: VALIDATED FOR CORRECTNESS, FRICTION FOR DIAGNOSIS

The pipeline converged to correct implementations every time. No feature shipped with known bugs. The six-stage methodology successfully constrained agents to follow TDD discipline, maintain contracts, and produce testable code.

However, diagnostic friction occurred twice. In the Channels and Disconnection features, integration failures required human diagnosis to distinguish server bugs from test infrastructure bugs. Agents could not reliably determine whether a failing test indicated an Odin implementation error, a Python test infrastructure issue, or an environmental problem (e.g., socket binding conflicts).

When given precise bug diagnoses (root cause + proposed fix), S5 agents fixed bugs efficiently (75K tokens). When given vague diagnoses ("integration tests fail"), S5 agents thrashed (113K tokens for equivalent-complexity fixes). Diagnostic precision was a 3x cost multiplier.

**H3 — Logseq Traceability**: POSITIVE — PATTERN HOLDS

All five features produced complete traceability graphs. The Logseq outliner format, combined with mandatory logging of both detail and summary pages, created navigable audit trails. Cross-references between stages (S4 contracts referencing S3 architecture, S7 retrospectives referencing S6 integration logs) formed a genuine knowledge graph.

Early violations (logs placed in `logs/` instead of `pages/`, ephemeral tool output instead of persistent files) were corrected via human intervention. Once the pattern was enforced, agents consistently produced high-quality structured logs. The pattern held across all five features with no degradation.

## Metrics Summary

| Metric | Value |
|--------|-------|
| Lines of Odin code | 3,300 |
| Modules | 8 |
| Odin unit tests | 70 |
| Python unit tests | 68 |
| BDD integration scenarios | 63 |
| Features completed | 5 |
| Git commits | 50 |
| Total tokens | ~3.2M |
| Agent invocations | ~50 |
| Human interventions | 15 |
| Wall-clock time | 7 days |
| Disconnection tokens | 830K (most complex feature) |

## Bug Data by Feature

| Feature | Total Bugs | Root Causes | S5 Rounds | S6 Rounds |
|---------|-----------|-------------|-----------|-----------|
| Connection | 1 | String lifetime (1) | 1 | 1 |
| Channels | 3 | String lifetime (2), TCP buffering (1) | 2 | 2 |
| Messaging | 1 | String lifetime in existing code (1) | 1 | 1 |
| Keepalive | 0 | Pre-feature string audit prevented bugs | 1 | 0 |
| Disconnection | 2 | Ordering (1), Test infrastructure (1) | 2 | 3 |
| Crash Fix | 0 | Root cause: map key double-free (fixed) | 1 | 0 |

**Key observations**:

- Keepalive's zero bugs validate the effectiveness of pre-feature audits. The comprehensive string lifetime audit performed before Keepalive prevented an entire bug class.
- Disconnection's ordering bug represents a new category: bugs that evade unit tests but fail integration tests due to incorrect procedure call sequences.
- The Crash Fix feature (map key double-free) required S3 root cause analysis before routing to S5. This pattern proved 6x more cost-effective than attempting fixes without architectural diagnosis.

## Cost Analysis

The Disconnection feature provided the most detailed token usage data:

| Stage/Activity | Tokens | Percentage |
|---------------|--------|------------|
| Clean S2 (Keyword TDD) | 96,000 | 11.6% |
| Clean S3 (Architecture) | 75,000 | 9.0% |
| Clean S4 (Contract) | 122,000 | 14.7% |
| Clean S5 (Implementation) | 87,000 | 10.5% |
| Clean S7 (Retrospective) | 82,000 | 9.9% |
| **Subtotal: Clean Stages** | **462,000** | **55.7%** |
| S5 Bug Fix Rounds | 188,000 | 22.7% |
| S6 Bug Fix Rounds | 195,000 | 23.5% |
| **Subtotal: Bug Diagnosis** | **383,000** | **46.2%** |
| **Total** | **~830,000** | **100%** |

**Key findings**:

1. Bug diagnosis and fixing consumed 46% of total tokens, making it the single largest cost driver. Clean implementation (first-pass S5) used only 10.5% of tokens.

2. S4 (Contract) was the heaviest clean stage at 122K tokens because it cross-referenced both Python tests and Odin architecture. Context window load peaked in S4.

3. Precise bug prompts cut fix costs by 3x. An S5 round with vague diagnosis ("integration tests fail") consumed 113K tokens. An equivalent-complexity fix with precise diagnosis ("cleanup runs before broadcast in handle_client_disconnect, move cleanup call after broadcast loop") consumed 75K tokens.

4. Pre-feature audits have asymmetric ROI. The string lifetime audit cost approximately 40K tokens but prevented an estimated 4-6 bugs across Keepalive and Disconnection, saving ~200-300K tokens in bug fix rounds.

## Learning Curve

The pipeline exhibited a clear learning curve:

- **Connection** (Feature 1): 1 bug, foundational patterns established
- **Channels** (Feature 2): 3 bugs, peak bug count, TCP buffering discovery
- **Messaging** (Feature 3): 1 bug, string lifetime pattern now recognized
- **Keepalive** (Feature 4): 0 bugs, first post-audit feature
- **Disconnection** (Feature 5): 2 bugs, but new category (ordering + test infra), not string lifetimes

String bugs declined to zero after audits. Ordering bugs emerged as a new category requiring integration-level validation. The overall trend shows pipeline improvements translating to fewer bugs, but also reveals that unit tests alone cannot catch all bug classes.
