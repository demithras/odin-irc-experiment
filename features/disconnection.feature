Feature: Client Disconnection
  As an IRC user
  I want to cleanly disconnect from the server
  So that other users are notified of my departure

  Background:
    Given a running IRC server
    And a registered client "alice"
    And a registered client "bob"
    And a registered client "charlie"

  Scenario: User quits with custom message
    Given "alice" has joined "#test"
    And "bob" has joined "#test"
    When "alice" sends QUIT with reason "Going to lunch"
    Then "bob" should receive ":alice!alice@localhost QUIT :Going to lunch"
    And "alice" should receive "ERROR :Closing Link: localhost (Going to lunch)"
    And "alice" connection should be closed

  Scenario: User quits without message
    Given "alice" has joined "#lobby"
    And "bob" has joined "#lobby"
    When "alice" sends QUIT with no reason
    Then "bob" should receive ":alice!alice@localhost QUIT :Client Quit"
    And "alice" should receive "ERROR :Closing Link: localhost (Client Quit)"
    And "alice" connection should be closed

  Scenario: Quit broadcasts to all joined channels
    Given "alice" has joined "#test"
    And "alice" has joined "#lobby"
    And "bob" has joined "#test"
    And "charlie" has joined "#lobby"
    When "alice" sends QUIT with reason "Bye all"
    Then "bob" should receive ":alice!alice@localhost QUIT :Bye all"
    And "charlie" should receive ":alice!alice@localhost QUIT :Bye all"

  Scenario: Channel is destroyed when last user quits
    Given "alice" has joined "#temp"
    When "alice" sends QUIT with reason "Goodbye"
    Then channel "#temp" should not exist

  Scenario: Quit before registration
    Given a connected client "dave"
    When "dave" sends QUIT with reason "Changed my mind"
    Then "dave" should receive "ERROR :Closing Link: localhost (Changed my mind)"
    And "dave" connection should be closed
    And no QUIT should be broadcast

  Scenario: Abnormal disconnection detected
    Given "alice" has joined "#test"
    And "bob" has joined "#test"
    When "alice" connection drops unexpectedly
    Then "bob" should receive ":alice!alice@localhost QUIT" containing "Connection"
    And "alice" should be removed from all channels

  Scenario: Server survives repeated connect-join-quit cycles
    Given a running IRC server
    When 20 clients connect, join "#stress", and quit in sequence
    Then a new client "final" can connect and register successfully
    And "final" can join "#stress"
    And "final" can send a message to "#stress"
