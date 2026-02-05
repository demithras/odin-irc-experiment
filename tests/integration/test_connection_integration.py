"""Integration tests for Connection feature using real IRC server binary."""
from pytest_bdd import scenario
import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

# Import step definitions - must import * to make steps available to pytest-bdd
from steps.connection_steps_integration import *

# Get absolute path to feature file
FEATURE_FILE = os.path.join(os.path.dirname(__file__), '..', '..', 'features', 'connection.feature')


# Scenario 1: Successful registration with NICK then USER
@scenario(FEATURE_FILE, 'Successful registration with NICK then USER')
def test_registration_nick_then_user():
    """Test successful registration when NICK is sent before USER."""
    pass


# Scenario 2: Successful registration with USER then NICK
@scenario(FEATURE_FILE, 'Successful registration with USER then NICK')
def test_registration_user_then_nick():
    """Test successful registration when USER is sent before NICK."""
    pass


# Scenario 3: Nickname already in use
@scenario(FEATURE_FILE, 'Nickname already in use')
def test_nickname_in_use():
    """Test that server rejects duplicate nicknames."""
    pass


# Scenario 4: Invalid nickname format
@scenario(FEATURE_FILE, 'Invalid nickname format')
def test_invalid_nickname_format():
    """Test that server rejects invalid nickname formats."""
    pass


# Scenario 5: Missing nickname
@scenario(FEATURE_FILE, 'Missing nickname')
def test_missing_nickname():
    """Test that server rejects empty NICK command."""
    pass


# Scenario 6: Duplicate USER command rejected
@scenario(FEATURE_FILE, 'Duplicate USER command rejected')
def test_duplicate_user_command():
    """Test that server rejects USER command after registration."""
    pass


# Scenario 7: Missing USER parameters
@scenario(FEATURE_FILE, 'Missing USER parameters')
def test_missing_user_parameters():
    """Test that server rejects incomplete USER command."""
    pass
