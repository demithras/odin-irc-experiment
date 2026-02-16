- **Stage 7 — Retro: Race Fix** #stage/7 #retrospective
  type:: stage-summary
  status:: complete
  stage:: 7
  feature:: [[Race Fix]]
  bead:: [[irc-slw]]
  detail-log:: [[Log — S7 Retro: Race Fix]]
  result:: Complete — skill created, agents updated, Pipeline Overview updated
  - **Summary**
    - Race Fix pipeline (S3-S7) complete for [[irc-slw]]
    - G5 + G6 race conditions fixed in S5, validated by S6
    - Pre-existing nickname key free-ordering bug discovered and fixed in S6
    - All tests pass: 68 Odin, 139 Python (including 5/5 stress loop)
  - **Deliverables**
    - Skill: `~/.claude/skills/correctness-refactor/SKILL.md` — correctness bug fix pipeline
    - Agent updates: stage-3 (concurrency), stage-5 (map key audit), stage-6 (stress test), CLAUDE.md (race prevention)
    - Pipeline Overview: race fix entry added, hypotheses updated
    - Human Decisions: Entry 16 logged (orchestrator direct fix)
  - **Key Lessons** (for future work)
    - After fixing ONE instance of a bug pattern, **grep for ALL instances** project-wide
    - 5x stress test loop is minimum for concurrency validation
    - LLDB + `malloc_error_break` is the tool of choice for Heisenbugs that ASAN/TSAN mask
    - `delete_key` before `delete(key)` is now a codified Odin pattern (Map Key Cleanup Audit)
  - **Related Pages**
    - [[Log — S7 Retro: Race Fix]] — full retrospective analysis
    - [[Stage 6 — Integration: Race Fix]] — S6 integration results
    - [[Stage 5 — Implementation: Race Fix]] — S5 TDD fixes
    - [[Pipeline Overview]] — project dashboard
    - [[irc-slw]] — race fix bead
    - [[irc-udf]] — original crash fix (same bug class)
    - [[Human Decisions]] — Entry 16
