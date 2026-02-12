- # Code Review — Gaps and Inconsistencies
  tags:: #review, #code-quality, #H1
  status:: complete
  date:: 2026-02-12
  - ## Summary
    - External developer review feedback: "Код как обычно, куча несостыковок и ненужных конструкций"
    - This page catalogs all identified **gaps and inconsistencies** in the Odin IRC server source code
    - Companion page: [[Code Review — Unnecessary Constructions]]
    - Session log: [[Log — Code Quality Review Session]]
  - ## P0 — Critical (bugs, data corruption, resource leaks in hot paths)
    - ### G1. Memory leak on nickname change — `client_set_nickname`
      file:: `src/client.odin:56`
      - `client_set_nickname` does `client.nickname = strings.clone(nickname)` without freeing the previous value
      - If a registered client sends a second NICK command, the old cloned string leaks
      - The unit test (`test_client_set_nickname`) manually calls `delete(client.nickname)` before re-setting, masking the bug in production code
      - `handle_nick` at `src/handlers.odin:40` calls `client_set_nickname` without freeing the old nickname first
    - ### G2. Memory leak on userinfo re-set — `client_set_userinfo`
      file:: `src/client.odin:96-98`
      - Same pattern as G1: `strings.clone` overwrites without freeing previous `username`/`realname`
      - `handle_user` checks `client_is_registered` to reject re-registration, so this is less likely to trigger, but the function itself is unsafe if called twice
    - ### G3. Old nickname never unregistered on re-NICK
      file:: `src/handlers.odin:34-40`
      - `handle_nick` calls `server_register_nickname` (clones + stores in `server.nicknames`), then `client_set_nickname` (clones for `client.nickname`)
      - On a re-NICK, the old nickname key stays permanently in `server.nicknames` — both a memory leak and a logical bug: the old nickname remains "taken" forever
      - Should call `server_unregister_client` equivalent for the old nickname before registering the new one
    - ### G4. Duplicated unregister logic
      file:: `src/server.odin:183-196` vs `src/server.odin:331-346`
      - `server_handle_client` cleanup block (lines 183-196) contains identical logic to `server_unregister_client` (lines 331-346)
      - One copy will drift from the other over time — classic maintenance trap
      - The cleanup block should call `server_unregister_client` instead of inlining the logic
    - ### G5. Race condition — user-to-user PRIVMSG
      file:: `src/handlers.odin:252`
      - `server_find_client_by_nickname` locks/unlocks mutex internally, returns a `^Client` pointer
      - Caller then uses the pointer **outside** the lock to call `client_send`
      - Target client could be freed by another thread between find and send — use-after-free
    - ### G6. Race condition — `server_broadcast_quit`
      file:: `src/server.odin:602-638`
      - Locks mutex to iterate `client.channels` and collect unique peers (lines 608-622)
      - Unlocks mutex, then sends to peers (lines 635-637)
      - Peers could disconnect and be freed between unlock and send
    - ### G7. Duplicate join not guarded — `handle_join`
      file:: `src/handlers.odin:505-507`
      - If a client JOINs a channel they're already in, `channel_add_member` silently overwrites (harmless for the map)
      - But `client_join_channel` (`src/client.odin:194`) calls `strings.clone(channel)` and adds a new key — leaking the previous clone and creating a duplicate entry
    - ### G8. `dispatch_command` allows pre-registration commands
      file:: `src/handlers.odin:840-863`
      - Unregistered clients can send PRIVMSG, JOIN, PART, QUIT before completing NICK+USER registration
      - RFC 1459/2812 requires registration before channel/messaging commands
      - Only `handle_user` has a registration check, and it rejects *re*-registration, not *missing* registration
  - ## P1 — High (incorrect behavior, misleading code, spec violations)
    - ### G9. `message_destroy` only frees `params`, not `prefix`
      file:: `src/message.odin:106-108`
      - `message_destroy` only calls `delete(message.params)`
      - Multiple callers allocate `prefix` via `fmt.aprintf` and must manually `defer delete(msg.prefix)`
      - Inconsistent ownership model: sometimes the struct owns `prefix`, sometimes the caller does
      - Every handler (JOIN, PART, PRIVMSG, QUIT broadcast) has to remember this — error-prone
    - ### G10. `validate_channel_name` too permissive
      file:: `src/validation.odin:122-133`
      - Only checks `name[0] == '#'` — accepts `"#"` alone, `"# spaces"`, `"#\x00"`, control characters
      - RFC 2812 Section 1.3: channel names must not contain spaces, `\x07` (BELL), commas, or colons
      - The test at line 147 even asserts `"#"` is valid, which most IRC servers reject
    - ### G11. `handle_user` doesn't validate username format
      file:: `src/handlers.odin:111`
      - Username is taken verbatim from `message.params[0]` without any format check
      - RFC 2812: usernames should not contain spaces, `@`, `!`, NUL, CR, LF
    - ### G12. `server_unregister_client` has misleading "Stub" comment
      file:: `src/server.odin:331`
      - Comment says `"Stub - not part of Connection feature"` but the function body is fully implemented (14 lines of logic)
      - Leftover comment from earlier development stage
    - ### G13. `server_broadcast_to_channel` mutex assumption undocumented/unenforced
      file:: `src/server.odin:351`
      - Comment says "Caller must hold clients_mutex" but there's no assertion or compile-time check
      - Callers must remember this convention — easy to violate
    - ### G14. Byte-by-byte buffer append
      file:: `src/server.odin:146-148`, `src/server.odin:178-180`
      - `for i := 0; i < bytes_read; i += 1 { append(&persistent_buffer, recv_buffer[i]) }` — appends one byte at a time
      - Same pattern at lines 178-180 for remainder
      - Should use `append(&persistent_buffer, ..recv_buffer[:bytes_read])` or similar bulk operation
  - ## P2 — Medium (design gaps, non-idiomatic patterns)
    - ### G15. O(n) linear scan to find map key by value — 4 occurrences
      file:: `src/server.odin:188-193`, `src/server.odin:337-342`, `src/server.odin:467-472`, `src/handlers.odin:583-589`
      - Pattern: iterate all entries in a map to find a key whose value matches a pointer, then delete the key
      - This exists because the code needs to free cloned string keys, but the key is looked up by value (pointer comparison)
      - Could be avoided by storing the key alongside the value, or using a bidirectional map
    - ### G16. Hardcoded `"localhost"` everywhere
      file:: `src/server.odin:122`, `src/replies.odin:115`
      - `hostname` is always `"localhost"` — passed to `client_create`, cloned, stored, but never comes from actual DNS/IP resolution
      - Prefix format is hardcoded as `nick!nick@localhost` in every handler
      - The hostname field on Client exists but provides no value beyond the constant
    - ### G17. `format_reply` hardcodes `:server` as server name
      file:: `src/replies.odin:115`
      - All numeric replies use `:server` as the prefix instead of using `server.host` or a configurable name
      - Inconsistent with having a `host` field on Server
    - ### G18. No graceful shutdown mechanism
      file:: `src/server.odin:19`, `src/server.odin:85`, `src/server.odin:95`
      - `server.running` is set to `true` in `server_run` and checked in `server_accept_connections`
      - No code path sets it back to `false` — the server can only be terminated by killing the process
    - ### G19. Unreachable return statement
      file:: `src/server.odin:782`
      - `buffer_extract_messages` has `return messages, ""` after an infinite `for` loop
      - All exits are via `return` inside the loop — line 782 is dead code
    - ### G20. `test_handle_quit_broadcast_ordering_bug` — stale test name/comments
      file:: `src/handlers.odin:717-772`
      - Test name says "bug" but the code has already been fixed (broadcast happens before removal)
      - 15 lines of comments describe a bug that no longer exists
      - Test passes and verifies correct behavior, but the name/comments are misleading
