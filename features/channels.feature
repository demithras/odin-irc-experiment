Feature: Channel Operations
  As an IRC user
  I want to join and leave channels
  So that I can participate in group conversations

  Background:
    Given a running IRC server
    And a registered client "alice"
    And a registered client "bob"

  Scenario: User creates and joins a new channel
    When "alice" joins "#test"
    Then "alice" should receive ":alice!alice@localhost JOIN #test"
    And "alice" should receive RPL_NAMREPLY for "#test" containing "alice"
    And "alice" should receive RPL_ENDOFNAMES for "#test"

  Scenario: Second user joins existing channel
    Given "alice" has joined "#lobby"
    When "bob" joins "#lobby"
    Then "alice" should receive ":bob!bob@localhost JOIN #lobby"
    And "bob" should receive ":bob!bob@localhost JOIN #lobby"
    And "bob" should receive RPL_NAMREPLY for "#lobby" containing "alice bob"
    And "bob" should receive RPL_ENDOFNAMES for "#lobby"

  Scenario: User joins multiple channels
    When "alice" joins "#test"
    And "alice" joins "#lobby"
    And "alice" joins "#random"
    Then "alice" should be in 3 channels

  Scenario: User leaves a channel
    Given "alice" has joined "#test"
    And "bob" has joined "#test"
    When "alice" sends PART "#test" with reason "Goodbye"
    Then "alice" should receive ":alice!alice@localhost PART #test :Goodbye"
    And "bob" should receive ":alice!alice@localhost PART #test :Goodbye"

  Scenario: Invalid channel name
    When "alice" sends JOIN "invalid"
    Then "alice" should receive ERR_NOSUCHCHANNEL

  Scenario: Part from non-existent channel
    When "alice" sends PART "#nonexistent"
    Then "alice" should receive ERR_NOSUCHCHANNEL

  Scenario: Part from channel user is not in
    Given "bob" has joined "#test"
    When "alice" sends PART "#test"
    Then "alice" should receive ERR_NOTONCHANNEL
