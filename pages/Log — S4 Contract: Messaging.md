- **Log — S4 Contract: Messaging** #log/detail #stage/4
  type:: log
  status:: complete
  stage:: 4
  feature:: [[Messaging]]
  summary-page:: [[Stage 4 — Contract: Messaging]]
    - **Agent**: S4 Contract
    - **Feature**: Private [[Messaging]] (PRIVMSG)
    - **Date**: 2026-02-09
    - **Status**: ✅ ALIGNED (with 1 critical gap)
  - **Contract Clause Analysis**
    - **Clause 1: PRIVMSG to Channel** #contract/clause
      - **Test expects**:
      - Input: `PRIVMSG #test :Hello everyone!\r\n` (from alice)
      - Output to recipients: `:alice!alice@localhost PRIVMSG #test :Hello everyone!\r\n`
      - Sender (alice) receives NO echo
      - Only channel members receive the message
      - Format: `:<sender_nick>!<sender_nick>@localhost PRIVMSG <channel> :<text>\r\n`
      - **Python implementation**:
      - MockIRCServer.process_privmsg (line 269-334)
      - Line 302: `f":{sender_nick}!{sender_nick}@localhost PRIVMSG {target} :{message_text}\r\n"`
      - Line 303-305: Broadcast to all members EXCEPT sender
      - MockBackend.send_privmsg (line 274-298)
      - Feeds messages to recipients via member_responses dict
      - **Odin skeleton**:
      - handle_privmsg (handlers.odin, line 154-177) — **STUB ONLY**
      - Contains TODO comments for implementation
      - No actual logic yet
      - Expected to use message_format() to construct reply
      - **Status**: ✅ ALIGNED
      - **Contract clause**:
          - ```
            Input: PRIVMSG <channel> :<text>\r\n
            Behavior:
              - Validate channel exists (server.channels map)
              - Validate sender is member of channel
              - Format PRIVMSG with sender prefix
              - Broadcast to all channel members EXCEPT sender
            Output (to recipients): :<sender>!<sender>@localhost PRIVMSG <channel> :<text>\r\n
            Output (to sender): None (no echo)
            Error cases:
              - Channel doesn't exist → ERR_NOSUCHCHANNEL (403)
              - Sender not in channel → ERR_CANNOTSENDTOCHAN (404)
            ```
    - **Clause 2: PRIVMSG to User** #contract/clause
      - **Test expects**:
      - Input: `PRIVMSG bob :Hi Bob, private message\r\n` (from alice)
      - Output to bob: `:alice!alice@localhost PRIVMSG bob :Hi Bob, private message\r\n`
      - Sender (alice) receives NO echo
      - Format: `:<sender_nick>!<sender_nick>@localhost PRIVMSG <target_nick> :<text>\r\n`
      - **Python implementation**:
      - MockIRCServer.process_privmsg (line 269-334)
      - Lines 313-318: Look up target client by nickname
      - Line 328: `f":{sender_nick}!{sender_nick}@localhost PRIVMSG {target} :{message_text}\r\n"`
      - Line 329: Deliver to single target_client
      - **Odin skeleton**:
      - handle_privmsg (handlers.odin, line 154-177) — **STUB ONLY**
      - TODO comments mention user path (lines 169-172)
      - Will need server_find_client_by_nickname helper
      - **Status**: ✅ ALIGNED
      - **Contract clause**:
          - ```
            Input: PRIVMSG <nickname> :<text>\r\n
            Behavior:
              - Look up target client by nickname (server_find_client_by_nickname)
              - Validate target exists
              - Format PRIVMSG with sender prefix
              - Send to target client only
            Output (to target): :<sender>!<sender>@localhost PRIVMSG <target> :<text>\r\n
            Output (to sender): None (no echo)
            Error cases:
              - Target doesn't exist → ERR_NOSUCHNICK (401)
            ```
    - **Clause 3: ERR_NOSUCHNICK (401)** #contract/clause
      - **Test expects**:
      - Input: `PRIVMSG nonexistent :Hello?\r\n` (from alice)
      - Output to alice: `:server 401 alice nonexistent :No such nick/channel\r\n`
      - Code: 401
      - Format: `:server 401 <sender_nick> <target> :No such nick/channel\r\n`
      - **Python implementation**:
      - MockIRCServer.process_privmsg (line 320-325)
      - Line 323: `f":server 401 {sender_nick} {target} :No such nick/channel\r\n"`
      - Returned as sender_responses
      - **Odin skeleton**:
      - send_err_nosuchnick (replies.odin, line 222-228) — **STUB ONLY**
      - Has signature: `proc(server: ^Server, client: ^Client, target: string)`
      - TODO comments indicate format (line 223)
      - Needs implementation using format_reply
      - **Status**: ✅ ALIGNED
      - **Expected implementation**:
          - ```odin
            send_err_nosuchnick :: proc(server: ^Server, client: ^Client, target: string) {
                reply := format_reply(server, client, ERR_NOSUCHNICK, []string{target}, "No such nick/channel")
                defer delete(reply)
                client_send(client, reply)
            }
            ```
      - **Contract clause**:
          - ```
            Input: PRIVMSG to non-existent user
            Output: :server 401 <sender> <target> :No such nick/channel\r\n
            Params: [target]
            Trailing: "No such nick/channel"
            ```
    - **Clause 4: ERR_NOSUCHCHANNEL (403)** #contract/clause
      - **Test expects**:
      - Input: `PRIVMSG #nonexistent :Hello?\r\n` (from alice)
      - Output to alice: `:server 403 alice #nonexistent :No such channel\r\n`
      - Code: 403
      - Format: `:server 403 <sender_nick> <channel> :No such channel\r\n`
      - **Python implementation**:
      - MockIRCServer.process_privmsg (line 286-291)
      - Line 289: `f":server 403 {sender_nick} {target} :No such channel\r\n"`
      - Returned as sender_responses
      - **Odin skeleton**:
      - send_err_nosuchchannel (replies.odin, line 204-209) — **ALREADY IMPLEMENTED**
      - Line 207: `format_reply(server, client, ERR_NOSUCHCHANNEL, []string{channel_name}, "No such channel")`
      - Used by handle_join and handle_part
      - **Status**: ✅ ALIGNED
      - **Contract clause**:
          - ```
            Input: PRIVMSG to non-existent channel
            Output: :server 403 <sender> <channel> :No such channel\r\n
            Params: [channel]
            Trailing: "No such channel"
            ```
    - **Clause 5: ERR_CANNOTSENDTOCHAN (404)** #contract/clause
      - **Test expects**:
      - Input: `PRIVMSG #private :Let me in!\r\n` (from alice, not in #private)
      - Output to alice: `:server 404 alice #private :Cannot send to channel\r\n`
      - Code: 404
      - Format: `:server 404 <sender_nick> <channel> :Cannot send to channel\r\n`
      - **Python implementation**:
      - MockIRCServer.process_privmsg (line 293-298)
      - Line 296: `f":server 404 {sender_nick} {target} :Cannot send to channel\r\n"`
      - Returned as sender_responses
      - **Odin skeleton**:
      - send_err_cannotsendtochan (replies.odin, line 230-236) — **STUB ONLY**
      - Has signature: `proc(server: ^Server, client: ^Client, channel: string)`
      - TODO comments indicate format (line 231)
      - Needs implementation using format_reply
      - **Status**: ✅ ALIGNED
      - **Expected implementation**:
          - ```odin
            send_err_cannotsendtochan :: proc(server: ^Server, client: ^Client, channel: string) {
                reply := format_reply(server, client, ERR_CANNOTSENDTOCHAN, []string{channel}, "Cannot send to channel")
                defer delete(reply)
                client_send(client, reply)
            }
            ```
      - **Contract clause**:
          - ```
            Input: PRIVMSG to channel sender is not in
            Output: :server 404 <sender> <channel> :Cannot send to channel\r\n
            Params: [channel]
            Trailing: "Cannot send to channel"
            ```
    - **Clause 6: ERR_NORECIPIENT (411)** #contract/clause
      - **Test expects**:
      - Input: `PRIVMSG\r\n` (missing recipient)
      - Output to alice: `:server 411 alice :No recipient given (PRIVMSG)\r\n`
      - Code: 411
      - Format: `:server 411 <sender_nick> :No recipient given (PRIVMSG)\r\n`
      - **Python implementation**:
      - MockIRCServer.process_raw (line 256-261)
      - Line 261: `f":server 411 {nick} :No recipient given (PRIVMSG)\r\n"`
      - Checks `len(parts) < 2` for PRIVMSG command
      - **Odin skeleton**:
      - send_err_norecipient (replies.odin, line 238-244) — **STUB ONLY**
      - Has signature: `proc(server: ^Server, client: ^Client, command: string)`
      - TODO comments indicate format includes command name (line 239)
      - Needs implementation using format_reply
      - **Status**: ✅ ALIGNED
      - **Expected implementation**:
          - ```odin
            send_err_norecipient :: proc(server: ^Server, client: ^Client, command: string) {
                trailing := fmt.aprintf("No recipient given (%s)", command)
                defer delete(trailing)
                reply := format_reply(server, client, ERR_NORECIPIENT, []string{}, trailing)
                defer delete(reply)
                client_send(client, reply)
            }
            ```
      - **Contract clause**:
          - ```
            Input: PRIVMSG (no parameters)
            Output: :server 411 <sender> :No recipient given (PRIVMSG)\r\n
            Params: []
            Trailing: "No recipient given (PRIVMSG)"
            ```
    - **Clause 7: ERR_NOTEXTTOSEND (412)** #contract/clause
      - **Test expects**:
      - Input: `PRIVMSG bob\r\n` (missing text)
      - Output to alice: `:server 412 alice :No text to send\r\n`
      - Code: 412
      - Format: `:server 412 <sender_nick> :No text to send\r\n`
      - **Python implementation**:
      - MockIRCServer.process_raw (line 263-265)
      - Line 265: `f":server 412 {nick} :No text to send\r\n"`
      - Checks if `:` not in raw_command OR `:` is at end
      - **Odin skeleton**:
      - send_err_notexttosend (replies.odin, line 246-251) — **STUB ONLY**
      - Has signature: `proc(server: ^Server, client: ^Client)`
      - TODO comments indicate format (line 247)
      - Needs implementation using format_reply
      - **Status**: ✅ ALIGNED
      - **Expected implementation**:
          - ```odin
            send_err_notexttosend :: proc(server: ^Server, client: ^Client) {
                reply := format_reply(server, client, ERR_NOTEXTTOSEND, []string{}, "No text to send")
                defer delete(reply)
                client_send(client, reply)
            }
            ```
      - **Contract clause**:
          - ```
            Input: PRIVMSG <target> (no text after recipient)
            Output: :server 412 <sender> :No text to send\r\n
            Params: []
            Trailing: "No text to send"
            ```
  - **RealBackend Gap Analysis — CRITICAL FOR S6**
    - **Current State**
      - **ServerBackend base class** (server_backend.py, lines 6-117):
      - Has: `setup_client`, `setup_registered_client`, `send_nick`, `send_user`, `send_raw`, `send_join`, `send_part`, `get_client_channels`
      - **Missing**: `send_privmsg`
      - **MockBackend** (server_backend.py, lines 120-299):
      - Has: `send_privmsg` (lines 274-298) — ✅ IMPLEMENTED
      - Calls `mock_server.process_privmsg`
      - Feeds sender error responses and recipient messages to clients
      - **RealBackend** (server_backend.py, lines 301-525):
      - **Missing**: `send_privmsg` — ⚠️ GAP IDENTIFIED
      - Needs implementation before S6 integration tests
    - **Required Implementation for RealBackend.send_privmsg**
        - ```python
          def send_privmsg(self, sender_name, target, message_text):
              """Send PRIVMSG command for a client.
          
              Args:
                  sender_name: Client identifier sending the message
                  target: Channel name or user nickname
                  message_text: Message content
          
              Returns:
                  List of response strings (empty if successful, error if failed)
              """
              client = self.clients[sender_name]
              client.send_raw(f"PRIVMSG {target} :{message_text}")
              time.sleep(0.05)  # Allow server to process
          
              # Read error responses (if any)
              # Possible errors: 401, 403, 404, 411, 412
              responses = self._read_responses(client, max_messages=1, stop_codes=["401", "403", "404", "411", "412"])
              for msg in responses:
                  client.messages.append(msg)
          
              # If target is channel, read PRIVMSG delivery for OTHER clients in channel
              # If target is user, read PRIVMSG delivery for target client
              if target.startswith("#"):
                  # Channel message - read responses for all other clients in channel
                  for other_name, other_client in self.clients.items():
                      if other_name != sender_name:
                          # Check if other_client is in channel (need to track membership)
                          other_responses = self._read_responses(other_client, max_messages=1, timeout=0.2)
                          for msg in other_responses:
                              other_client.messages.append(msg)
              else:
                  # Direct message - read response for target client
                  for other_name, other_client in self.clients.items():
                      if other_name != sender_name:
                          # Try to read - only target will receive message
                          other_responses = self._read_responses(other_client, max_messages=1, timeout=0.2)
                          for msg in other_responses:
                              other_client.messages.append(msg)
          
              # Return error responses if any (empty list if successful)
              return responses
          ```
      - **Challenge**: Same multi-client notification problem as [[Channels]] feature.
      - When alice sends PRIVMSG to #lobby, bob and charlie must receive the message
      - RealBackend needs to poll ALL client sockets after send_privmsg
      - Already solved in send_join/send_part — same pattern applies here
    - **S6 Integration Strategy**
      - 1. Add `send_privmsg` to RealBackend (based on existing `send_join` pattern)
      - 2. Reuse `_read_responses` with timeout for multi-client polling
      - 3. Track channel membership locally in `_client_channels` (already exists for JOIN/PART)
      - 4. Test error cases first (401, 403, 404, 411, 412) — single client, no polling needed
      - 5. Test success cases (channel broadcast, direct message) — multi-client polling required
  - **Message Format Alignment**
    - **PRIVMSG to Channel Format**
      - **Mock produces**: `f":{sender_nick}!{sender_nick}@localhost PRIVMSG {target} :{message_text}\r\n"` (line 302, mock_irc_server.py)
      - **Odin must produce**: `message_format(&privmsg)` where:
        - `privmsg.prefix = fmt.aprintf("%s!%s@localhost", client.nickname, client.nickname)`
        - `privmsg.command = "PRIVMSG"`
        - `privmsg.params = [target]`
        - `privmsg.trailing = message_text`
      - **Alignment**: ✅ ALIGNED — `message_format` produces `:<prefix> <command> <params[0]> :<trailing>\r\n`
    - **PRIVMSG to User Format**
      - Same as channel format, just different target
      - **Alignment**: ✅ ALIGNED
    - **ERR_NOSUCHNICK (401)**
      - **Mock produces**: `f":server 401 {sender_nick} {target} :No such nick/channel\r\n"` (line 323)
      - **Odin must produce**: `format_reply(server, client, 401, []string{target}, "No such nick/channel")`
      - **Alignment**: ✅ ALIGNED
    - **ERR_NOSUCHCHANNEL (403)**
      - **Mock produces**: `f":server 403 {sender_nick} {target} :No such channel\r\n"` (line 289)
      - **Odin must produce**: `format_reply(server, client, 403, []string{target}, "No such channel")`
      - **Alignment**: ✅ ALIGNED (already implemented)
    - **ERR_CANNOTSENDTOCHAN (404)**
      - **Mock produces**: `f":server 404 {sender_nick} {target} :Cannot send to channel\r\n"` (line 296)
      - **Odin must produce**: `format_reply(server, client, 404, []string{target}, "Cannot send to channel")`
      - **Alignment**: ✅ ALIGNED
    - **ERR_NORECIPIENT (411)**
      - **Mock produces**: `f":server 411 {nick} :No recipient given (PRIVMSG)\r\n"` (line 261)
      - **Odin must produce**: `format_reply(server, client, 411, []string{}, "No recipient given (PRIVMSG)")`
      - **Alignment**: ✅ ALIGNED
    - **ERR_NOTEXTTOSEND (412)**
      - **Mock produces**: `f":server 412 {nick} :No text to send\r\n"` (line 265)
      - **Odin must produce**: `format_reply(server, client, 412, []string{}, "No text to send")`
      - **Alignment**: ✅ ALIGNED
  - **Summary**
    - **Clauses checked**: 7
    - PRIVMSG to channel
    - PRIVMSG to user
    - ERR_NOSUCHNICK (401)
    - ERR_NOSUCHCHANNEL (403)
    - ERR_CANNOTSENDTOCHAN (404)
    - ERR_NORECIPIENT (411)
    - ERR_NOTEXTTOSEND (412)
    - **Misalignments found**: 0
    - **RealBackend gaps**: 1 (send_privmsg missing)
    - **Confidence level for S5/S6 alignment**: 95%
    - **Risks**:
    - 1. RealBackend.send_privmsg needs implementation before S6 (medium risk)
    - 2. Multi-client polling already solved in [[Channels]], same pattern applies (low risk)
    - 3. Error code numeric constants already defined in replies.odin (no risk)
    - 4. Message formatting functions (message_format, format_reply) proven in [[Connection]] and [[Channels]] (no risk)
    - **Recommendation**: Proceed to S5 with high confidence. Flag RealBackend gap for S6 agent.
    - **Signed**: S4 Contract Agent
    - **Date**: 2026-02-09
