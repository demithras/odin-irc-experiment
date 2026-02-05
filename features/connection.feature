Feature: Client Connection and Registration
  As an IRC client
  I want to connect and register with the server
  So that I can participate in IRC communication

  Background:
    Given a running IRC server

  Scenario: Successful registration with NICK then USER
    Given a connected client "alice"
    When "alice" sends NICK "alice"
    And "alice" sends USER "alice" "0" "*" "Alice Smith"
    Then "alice" should receive RPL_WELCOME
    And "alice" should receive RPL_YOURHOST
    And "alice" should receive RPL_CREATED
    And "alice" should receive RPL_MYINFO

  Scenario: Successful registration with USER then NICK
    Given a connected client "bob"
    When "bob" sends USER "bob" "0" "*" "Bob Jones"
    And "bob" sends NICK "bob"
    Then "bob" should receive RPL_WELCOME
    And "bob" should receive RPL_YOURHOST
    And "bob" should receive RPL_CREATED
    And "bob" should receive RPL_MYINFO

  Scenario: Nickname already in use
    Given a registered client "alice"
    And a connected client "bob"
    When "bob" sends NICK "alice"
    Then "bob" should receive ERR_NICKNAMEINUSE

  Scenario: Invalid nickname format
    Given a connected client "charlie"
    When "charlie" sends NICK "123invalid"
    Then "charlie" should receive ERR_ERRONEUSNICKNAME
    When "charlie" sends NICK "nick with spaces"
    Then "charlie" should receive ERR_ERRONEUSNICKNAME
    When "charlie" sends NICK "verylongnickname123"
    Then "charlie" should receive ERR_ERRONEUSNICKNAME

  Scenario: Missing nickname
    Given a connected client "dave"
    When "dave" sends NICK ""
    Then "dave" should receive ERR_NONICKNAMEGIVEN

  Scenario: Duplicate USER command rejected
    Given a registered client "eve"
    When "eve" sends USER "eve2" "0" "*" "Eve Again"
    Then "eve" should receive ERR_ALREADYREGISTRED

  Scenario: Missing USER parameters
    Given a connected client "frank"
    When "frank" sends NICK "frank"
    And "frank" sends "USER frank"
    Then "frank" should receive ERR_NEEDMOREPARAMS
