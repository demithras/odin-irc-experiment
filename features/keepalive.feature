Feature: Connection Keepalive
  As an IRC client
  I want to respond to PING requests
  So that the server knows my connection is alive

  Background:
    Given a running IRC server
    And a registered client "alice"

  Scenario: Client sends PING and receives PONG
    When "alice" sends PING "12345"
    Then "alice" should receive "PONG localhost :12345"

  Scenario: Multiple PING requests
    When "alice" sends PING "token1"
    And "alice" sends PING "token2"
    And "alice" sends PING "token3"
    Then "alice" should receive "PONG localhost :token1"
    And "alice" should receive "PONG localhost :token2"
    And "alice" should receive "PONG localhost :token3"

  Scenario: PING with empty token
    When "alice" sends PING ""
    Then "alice" should receive "PONG localhost"

  Scenario: PING with complex token
    When "alice" sends PING "LAG1234567890"
    Then "alice" should receive "PONG localhost :LAG1234567890"

  Scenario: Client sends PONG (no-op in MVP)
    When "alice" sends PONG "anything"
    Then "alice" should not receive any error
