- # Log — S3 Root Cause: Crash Fix #crash-fix #root-cause
  type:: log
  feature:: crash-fix
  stage:: S3
  bead:: irc-udf
  date:: 2026-02-11
  - ## Allocation Ownership Map
    - ### Three Independent String Allocations Per Channel
      - **Alloc A — `server.channels` map key**
        - Created: `handle_join` (handlers.odin:502) — `server.channels[strings.clone(channel_name)] = channel`
        - Owner: `server.channels` map
        - Expected free: When channel is destroyed and removed from server map
      - **Alloc B — `client.channels` map key**
        - Created: `client_join_channel` (client.odin:194) — `client.channels[strings.clone(channel)] = true`
        - Owner: `client.channels` map
        - Expected free: When client leaves channel or client is destroyed
      - **Alloc C — `channel.name`**
        - Created: `channel_create` (channel.odin:15) — `channel.name = strings.clone(name)`
        - Owner: `Channel` struct
        - Expected free: `channel_destroy` (channel.odin:22) — `delete(channel.name)`
  - ## Bug Analysis: `server_remove_client_from_channels` (server.odin:444-483)
    - ### Bug 1: Use-After-Free in server.channels key lookup (server.odin:466-472)
      - **Code path**: When channel is empty after removing client:
        ```
        // Line 466-471: Find and free the server.channels map key
        for key, ch in server.channels {
            if ch == channel {
                delete(key)    // ← FREES Alloc A
                break
            }
        }
        delete_key(&server.channels, channel_name)  // ← Line 472: Searches map using channel_name
        ```
      - **Problem**: `channel_name` on line 449 is a string slice from `client.channels` (Alloc B). After `delete(key)` frees Alloc A, `delete_key` must search `server.channels` by comparing keys. But the key was JUST freed! The comparison reads freed memory.
      - **Actually**: Wait — `delete_key` uses `channel_name` (from client.channels) to find the entry, not the freed key. The freed key IS the entry to be found. So `delete_key` compares the FREED key (Alloc A) against `channel_name` (Alloc B). This IS use-after-free — it reads the freed Alloc A during map lookup.
      - **Severity**: HIGH — reads freed memory during hash/comparison
    - ### Bug 2: Dangling pointers in returned array (server.odin:449-451 + 477-479)
      - **Code path**:
        ```
        // Line 449-451: Collect channel names from client.channels
        for channel_name in client.channels {
            append(&channel_names, channel_name)  // ← stores slice from Alloc B
        }
        // ... later ...
        // Line 477-479: Free all client.channels keys
        for key in client.channels {
            delete(key)   // ← FREES Alloc B
        }
        ```
      - **Problem**: `channel_names` stores string slices pointing to Alloc B memory. Then Alloc B is freed. The returned array contains dangling pointers.
      - **Who uses it?**: `handle_quit` (handlers.odin:636) — `defer delete(channels)` only deletes the array, not the strings. But `handle_client_disconnect` (handlers.odin:780) does the same. Neither reads the strings after `server_remove_client_from_channels` returns, so this is a latent bug (dangling pointers exist but happen not to be dereferenced in current code).
      - **Severity**: MEDIUM — latent, would crash if anyone reads the returned strings
    - ### Bug 3: Double-free in `client_destroy` (client.odin:40-51)
      - **Code path**: After `server_remove_client_from_channels` runs:
        - Lines 477-479 free all `client.channels` keys (Alloc B) and clear the map
        - Later, `client_destroy` (client.odin:46-48) iterates `client.channels` and frees keys again
        ```
        // client_destroy lines 46-48
        for key in client.channels {
            delete(key)   // ← Double-free! Already freed in server_remove_client_from_channels
        }
        ```
      - **Guard**: `clear(&client.channels)` at line 480 empties the map, so `client_destroy`'s loop finds nothing. This is NOT a double-free in practice — the clear() acts as a guard.
      - **Severity**: LOW — currently guarded by clear(), but fragile
    - ### The SAME pattern in `handle_part` (handlers.odin:583-589)
      - Identical use-after-free: `delete(key)` then `delete_key(&server.channels, channel_name)`
      - Same bug as Bug 1, triggered on every PART from a channel where client is last member
  - ## Root Cause Summary
    - **Primary bug**: Bug 1 — use-after-free when `delete_key` searches `server.channels` after the key has been freed
    - **This is cumulative**: Each cycle, the freed memory may be reused by the allocator. After enough cycles, the allocator's own bookkeeping gets corrupted, leading to `malloc: pointer being freed was not allocated`
    - **The crash at ~19 cycles**: Each connect-join-quit cycle allocates and frees channel name strings. After ~19 cycles, the allocator reuses a freed address for a new allocation, then the old free corrupts the new allocation's metadata
  - ## Proposed Fix: Reorder operations
    - **Fix for Bug 1**: Call `delete_key` BEFORE freeing the key string
      ```
      // FIXED order:
      for key, ch in server.channels {
          if ch == channel {
              delete_key(&server.channels, channel_name)  // remove entry first
              delete(key)    // THEN free the key string
              break
          }
      }
      ```
      - Actually this is still wrong — we can't use `channel_name` after removing. Better approach:
      ```
      // FIXED: Find key, remove from map, then free
      key_to_free: string
      for key, ch in server.channels {
          if ch == channel {
              key_to_free = key
              break
          }
      }
      delete_key(&server.channels, key_to_free)  // uses key_to_free while still valid
      delete(key_to_free)                         // THEN free
      ```
    - **Fix for Bug 2**: Clone strings for returned array instead of storing slices
      ```
      append(&channel_names, strings.clone(channel_name))
      ```
    - **Apply same fix to `handle_part`** (handlers.odin:583-589)
