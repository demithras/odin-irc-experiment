- **Status**: ✅ Aligned (with 1 RealBackend gap)
  id:: 67a9c1e4-8234-4567-89ab-001122334455
- **Agent**: S4 Contract Agreement
- **Feature**: [[Messaging]]
- **Hypothesis**: [[H2 — Pipeline Trust]]
- **Bead**: irc-97w
- **Date**: [[2026-02-09]]

---

## Inputs

- [[features/messaging.feature]] — 8 scenarios for PRIVMSG
  - Channel messaging
  - Direct user messaging
  - Error conditions (401, 403, 404, 411, 412)

- [[tests/steps/messaging_steps.py]] — Step definitions
  - `send_privmsg` step (line 14-17)
  - `send_raw` step (line 20-25)
  - Error verification steps (lines 45-77)

- [[tests/mock_irc_server.py]] — Protocol specification
  - `process_privmsg` (lines 269-334)
  - `process_raw` parameter validation (lines 256-265)

- [[tests/server_backend.py]] — Backend abstraction
  - MockBackend.send_privmsg ✅ implemented (lines 274-298)
  - RealBackend.send_privmsg ⚠️ **MISSING** (gap for S6)

- [[src/handlers.odin]] — Command handlers
  - `handle_privmsg` skeleton (lines 154-177) — stub only, TODO comments

- [[src/replies.odin]] — Error reply functions
  - `send_err_nosuchnick` (lines 222-228) — stub only
  - `send_err_cannotsendtochan` (lines 230-236) — stub only
  - `send_err_norecipient` (lines 238-244) — stub only
  - `send_err_notexttosend` (lines 246-251) — stub only
  - `send_err_nosuchchannel` ✅ already implemented (lines 204-209)

- [[src/message.odin]] — Message formatting
  - `message_format` ✅ proven in Connection/Channels (lines 110-140)

---

## Contract Clauses Verified

### 1. PRIVMSG to Channel #contract/clause
- **Input**: `PRIVMSG #test :Hello everyone!\r\n`
- **Output (to recipients)**: `:alice!alice@localhost PRIVMSG #test :Hello everyone!\r\n`
- **Output (to sender)**: None (no echo)
- **Validation**:
  - Channel must exist → ERR_NOSUCHCHANNEL (403)
  - Sender must be in channel → ERR_CANNOTSENDTOCHAN (404)
- **Status**: ✅ Aligned

### 2. PRIVMSG to User #contract/clause
- **Input**: `PRIVMSG bob :Hi Bob, private message\r\n`
- **Output (to target)**: `:alice!alice@localhost PRIVMSG bob :Hi Bob, private message\r\n`
- **Output (to sender)**: None (no echo)
- **Validation**:
  - Target user must exist → ERR_NOSUCHNICK (401)
- **Status**: ✅ Aligned

### 3. ERR_NOSUCHNICK (401) #contract/clause
- **Input**: `PRIVMSG nonexistent :Hello?\r\n`
- **Output**: `:server 401 alice nonexistent :No such nick/channel\r\n`
- **Format**: `format_reply(server, client, 401, []string{target}, "No such nick/channel")`
- **Status**: ✅ Aligned

### 4. ERR_NOSUCHCHANNEL (403) #contract/clause
- **Input**: `PRIVMSG #nonexistent :Hello?\r\n`
- **Output**: `:server 403 alice #nonexistent :No such channel\r\n`
- **Status**: ✅ Aligned (already implemented)

### 5. ERR_CANNOTSENDTOCHAN (404) #contract/clause
- **Input**: `PRIVMSG #private :Let me in!\r\n` (sender not in channel)
- **Output**: `:server 404 alice #private :Cannot send to channel\r\n`
- **Format**: `format_reply(server, client, 404, []string{channel}, "Cannot send to channel")`
- **Status**: ✅ Aligned

### 6. ERR_NORECIPIENT (411) #contract/clause
- **Input**: `PRIVMSG\r\n` (missing recipient)
- **Output**: `:server 411 alice :No recipient given (PRIVMSG)\r\n`
- **Format**: `format_reply(server, client, 411, []string{}, "No recipient given (PRIVMSG)")`
- **Status**: ✅ Aligned

### 7. ERR_NOTEXTTOSEND (412) #contract/clause
- **Input**: `PRIVMSG bob\r\n` (missing text)
- **Output**: `:server 412 alice :No text to send\r\n`
- **Format**: `format_reply(server, client, 412, []string{}, "No text to send")`
- **Status**: ✅ Aligned

---

## Gaps Identified

### RealBackend.send_privmsg — CRITICAL FOR S6

- **Location**: `tests/server_backend.py`, RealBackend class
- **Status**: ⚠️ **MISSING** — method not implemented
- **Impact**: S6 integration tests cannot run against real Odin server without this
- **Recommended Implementation**:
  ```python
  def send_privmsg(self, sender_name, target, message_text):
      client = self.clients[sender_name]
      client.send_raw(f"PRIVMSG {target} :{message_text}")
      time.sleep(0.05)

      # Read error responses (401, 403, 404, 411, 412)
      responses = self._read_responses(client, max_messages=1,
                                       stop_codes=["401", "403", "404", "411", "412"])

      # Multi-client polling for message delivery (same as send_join pattern)
      for other_name, other_client in self.clients.items():
          if other_name != sender_name:
              other_responses = self._read_responses(other_client, max_messages=1, timeout=0.2)
              for msg in other_responses:
                  other_client.messages.append(msg)

      return responses if responses else []
  ```
- **Pattern**: Same multi-client polling as Channels feature (send_join, send_part)
- **Risk**: Low — pattern already proven in S6 Integration for Channels

---

## Output

### Detail Log
- [[logs/s4-contract-messaging.md]] — Clause-by-clause analysis
  - 7 clauses checked
  - 0 misalignments
  - 1 RealBackend gap (send_privmsg)
  - Wire format comparison for all message types
  - Expected Odin implementations provided

### Contract Document Update
- [[docs/contract.md]] — Messaging clauses appended
  - PRIVMSG command specification
  - Error reply formats (401, 403, 404, 411, 412)
  - Message format alignment
  - RealBackend gap documentation

---

## Summary

**Clauses checked**: 7

**Misalignments**: 0

**RealBackend gaps**: 1 (send_privmsg)

**Confidence for S5**: 95%
- handle_privmsg skeleton has clear TODO comments
- Error reply stubs match Python expectations exactly
- message_format and format_reply proven in Connection/Channels
- Numeric constants (401-404, 411-412) already defined in replies.odin

**Confidence for S6**: 90%
- RealBackend.send_privmsg needs implementation
- Multi-client polling pattern already proven in Channels
- Expected implementation pattern documented

**Risks**:
1. RealBackend gap (medium) — flagged for S6 agent
2. Multi-client message delivery (low) — same as Channels, already solved

**Recommendation**: ✅ Proceed to S5 Implementation

---

## Evidence for Hypotheses

### [[H2 — Pipeline Trust]]
- Contract verification confirms Python tests and Odin skeleton are byte-level aligned
- All 7 PRIVMSG scenarios have matching protocol expectations
- Error codes (401-404, 411-412) defined identically in both layers
- Message formatting functions (message_format, format_reply) reused from Connection/Channels
- RealBackend gap identified BEFORE S5, preventing S6 surprises
- **Evidence**: Positive — contract catches integration gaps early

### [[H3 — Logseq Traceability]]
- Contract page links to:
  - Feature file (messaging.feature)
  - Step definitions (messaging_steps.py)
  - Mock server (mock_irc_server.py)
  - Backend abstraction (server_backend.py)
  - Odin handlers (handlers.odin)
  - Odin replies (replies.odin)
  - Detail log (logs/s4-contract-messaging.md)
  - Contract document (docs/contract.md)
- **Evidence**: Positive — full traceability from Gherkin → Python → Odin → logs

---

**Signed**: S4 Contract Agent
**Next Stage**: [[Stage 5 — Implementation: Messaging]]
