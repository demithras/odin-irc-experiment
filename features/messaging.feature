Feature: Private Messaging
  As an IRC user
  I want to send messages to channels and other users
  So that I can communicate effectively

  Background:
    Given a running IRC server
    And a registered client "alice"
    And a registered client "bob"
    And a registered client "charlie"

  Scenario: User sends message to channel
    Given "alice" has joined "#test"
    And "bob" has joined "#test"
    When "alice" sends PRIVMSG to "#test" with "Hello everyone!"
    Then "bob" should receive ":alice!alice@localhost PRIVMSG #test :Hello everyone!"
    And "alice" should not receive a PRIVMSG echo

  Scenario: Message broadcast to multiple channel members
    Given "alice" has joined "#lobby"
    And "bob" has joined "#lobby"
    And "charlie" has joined "#lobby"
    When "alice" sends PRIVMSG to "#lobby" with "Testing broadcast"
    Then "bob" should receive ":alice!alice@localhost PRIVMSG #lobby :Testing broadcast"
    And "charlie" should receive ":alice!alice@localhost PRIVMSG #lobby :Testing broadcast"
    And "alice" should not receive a PRIVMSG echo

  Scenario: User sends direct message to another user
    When "alice" sends PRIVMSG to "bob" with "Hi Bob, private message"
    Then "bob" should receive ":alice!alice@localhost PRIVMSG bob :Hi Bob, private message"
    And "alice" should not receive a PRIVMSG echo

  Scenario: Cannot send to non-existent user
    When "alice" sends PRIVMSG to "nonexistent" with "Hello?"
    Then "alice" should receive ERR_NOSUCHNICK

  Scenario: Cannot send to non-existent channel
    When "alice" sends PRIVMSG to "#nonexistent" with "Hello?"
    Then "alice" should receive ERR_NOSUCHCHANNEL

  Scenario: Cannot send to channel user is not in
    Given "bob" has joined "#private"
    When "alice" sends PRIVMSG to "#private" with "Let me in!"
    Then "alice" should receive ERR_CANNOTSENDTOCHAN

  Scenario: Missing message recipient
    When "alice" sends "PRIVMSG"
    Then "alice" should receive ERR_NORECIPIENT

  Scenario: Missing message text
    When "alice" sends "PRIVMSG bob"
    Then "alice" should receive ERR_NOTEXTTOSEND
