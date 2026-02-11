- **Stage 3 — Architecture: Disconnection** #stage/3 #feature/disconnection
  type:: stage-summary
  status:: complete
  stage:: 3
  feature:: [[Disconnection]]
  agent:: Stage 3 Architecture Agent
  hypothesis:: [[H1 — Idiomatic Odin]], [[H2 — Pipeline Trust]]
  input:: [[features/disconnection.feature]], existing codebase (`src/server.odin`, `src/handlers.odin`, `src/channel.odin`)
  output:: Skeleton procs in `src/handlers.odin`, `src/server.odin`, `src/replies.odin`
  detail-log:: [[Log — S3 Architecture: Disconnection]]
  - **Summary**: Designed architecture skeleton for client disconnection (QUIT command and abnormal TCP drops). Two handlers (`handle_quit`, `handle_client_disconnect`), three server helpers (`server_remove_client_from_channels`, `server_broadcast_quit`, `send_error_closing_link`).
  - **Procs created**:
    - `handle_quit` (handlers.odin) — processes QUIT command, sends ERROR, broadcasts QUIT, cleans up
    - `handle_client_disconnect` (handlers.odin) — handles abnormal disconnect (no ERROR sent)
    - `server_remove_client_from_channels` (server.odin) — removes client from all channels, destroys empty channels, returns channel list
    - `server_broadcast_quit` (server.odin) — broadcasts QUIT to unique peers across channels (deduplicates)
    - `send_error_closing_link` (replies.odin) — sends ERROR message before disconnect
  - **Integration points**:
    - `dispatch_command` already routes QUIT to `handle_quit` (no changes needed)
    - `server_handle_client` read loop now calls `handle_client_disconnect` on recv error/EOF
  - **Key design decisions** (see [[Log — S3 Architecture: Disconnection]] for full details):
    - Separate handlers for QUIT (sends ERROR) vs abnormal disconnect (no ERROR)
    - Centralized channel cleanup in `server_remove_client_from_channels`
    - Deduplication in `server_broadcast_quit` to prevent duplicate QUIT messages
    - Default reason "Client Quit" if QUIT has no trailing parameter
    - Quit before registration does not broadcast (no nickname)
  - **Compilation verification**: ✅ `odin check src/` passes with skeleton code
  - **Skeleton constraint**: All proc bodies contain ONLY TODO comments (20 actual TODO lines spanning 5 procs: 6+5+5+3+2=21 logical steps)
  - **Next stage**: [[Stage 4 — Contract: Disconnection]] (verify skeleton, define test-Odin agreement)
