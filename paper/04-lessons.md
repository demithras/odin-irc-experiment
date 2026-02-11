# Lessons Learned

The experiment produced 14 lessons across four categories: pipeline design, agent economics, technical/Odin-specific, and tooling/process.

## Pipeline Design

**1. Iterative per-feature beats waterfall**

Early attempts to complete all S2 stages, then all S3 stages, created brittle dependencies. When the S2 mock server architecture proved inadequate, all subsequent stages required rework. Switching to iterative-per-feature (each feature completes S2→S3→S4→S5→S6→S7 before starting the next) allowed earlier features to inform later ones and reduced coordination overhead.

**2. Strict TDD must be enforced**

Agents defaulted to writing tests and implementation code simultaneously, violating RED→GREEN→REFACTOR discipline. Human intervention was required to enforce strict TDD: write a failing test first, implement minimal passing code, then refactor. Without this enforcement, the pipeline collapsed into "write code and hope tests pass," eliminating the safety guarantees that justified the pipeline's complexity.

**3. S6 should never fix Odin bugs**

When integration tests failed, S6 agents were prohibited from modifying Odin source. All fixes routed back to S5 for proper TDD cycles (write failing Odin test, implement fix, verify). Early violations of this rule led to untested fixes and regression risk. The rule proved essential for maintaining pipeline integrity: every line of implementation code must have a corresponding test that caused it to be written.

**4. S3 skeleton-first prevents over-implementation**

In early features, S3 agents wrote complete procedure bodies instead of just signatures. Enforcing skeleton-only S3 (structs, procedure signatures, no bodies) forced genuine contract negotiation in S4 and genuine test-driven implementation in S5. Over-implemented S3 stages bypassed the pipeline's core value: separating "what" (contract) from "how" (implementation).

## Agent Economics

**5. Bug diagnosis is the primary cost driver**

In the Disconnection feature, bug diagnosis and fixing consumed 46% of tokens (383K of 830K total). Clean first-pass implementation used only 10.5%. This inverts common assumptions: in AI-assisted development, the bottleneck is not writing code but determining what is wrong when tests fail.

**6. Precise bug prompts cut fix cost 3x**

Vague prompts ("integration tests fail") led to 113K-token S5 rounds. Precise prompts ("cleanup runs before broadcast in handle_client_disconnect, move cleanup call after broadcast loop") consumed 75K tokens for equivalent-complexity fixes. Root cause analysis, even if performed by a separate stage (S3 for architectural diagnosis), paid for itself in reduced S5 thrashing.

**7. Pre-feature audits prevent entire bug classes**

The string lifetime audit (approximately 40K tokens) prevented an estimated 4-6 bugs in subsequent features, saving 200-300K tokens in bug fix rounds. The asymmetric ROI of proactive audits suggests that architecture and implementation stages should include targeted audits when patterns recur.

**8. S3 root cause analysis is high-ROI for bug fixes**

The Crash Fix feature (map key double-free) used S3 to perform root cause analysis before routing to S5. This pattern cost 5K tokens for S3 analysis but reduced the S5 fix to 44K tokens. The Disconnection feature, which skipped S3 analysis, consumed 275K tokens across multiple S5/S6 rounds for similar-complexity fixes. S3 analysis was 6x more cost-effective.

## Technical and Odin-Specific

**9. String lifetimes: Odin strings are slices, not owned**

Odin strings are `struct { data: ^u8, len: int }`, not independently allocated objects. Agents initially treated them like Go strings or Rust Strs, leading to use-after-free bugs when functions returned stack-allocated strings. The solution required explicit `strings.clone()` at return boundaries and corresponding `delete()` calls at consumption sites.

**10. Map key ordering: delete_key must precede delete(key_string)**

Odin's map implementation hashes and compares keys during `delete_key(&map, key)`. If the key string is freed before `delete_key`, the map operation reads freed memory. The correct sequence is `delete_key(&map, key)` then `delete(key_string)`. This is distinct from string slice lifetimes; it concerns map internals.

**11. TCP stream buffering: recv() can return multiple messages**

TCP is a stream protocol. A single `recv()` call can return multiple IRC messages (each terminated by `\r\n`). Early implementations assumed one `recv()` = one message, causing truncation bugs. The solution required buffering partial messages and splitting on `\r\n` delimiters.

**12. socket.shutdown vs socket.close: shutdown() sends TCP FIN**

`close()` deallocates the socket locally but does not notify the remote peer. `shutdown(SHUT_RDWR)` sends a TCP FIN packet, informing the remote peer that the connection is closing gracefully. Integration tests for disconnection required `shutdown()` before `close()` to ensure clients received proper notifications.

## Tooling and Process

**13. Agent logs must be persistent files, not ephemeral returns**

Early experiments returned logs as tool output (text strings in the orchestrator's context). This proved lossy: logs were truncated, formatting was lost, and cross-references between stages were difficult to establish. Mandating persistent files (`pages/Log — S<N> <Stage>: <Feature>.md`) in Logseq outline format ensured complete traceability.

**14. Context window = memory management**

The S4 stage (Contract) was the heaviest context consumer (122K tokens) because it cross-referenced both Python tests and Odin architecture. Clean stages averaged 96K tokens; bug fix rounds averaged 190K tokens. This suggests that context window size is a hard constraint on agent workflow design. Stages must be bounded to fit within token limits, or they require chunking strategies (e.g., per-module contracts instead of full-feature contracts).
