# tests/test_telnyx_adapter.py

import pytest
import asyncio
from unittest.mock import AsyncMock, patch

from adk.integrations.telnyx_adapter import TelnyxAdapter
from adk.telephony.session import VoiceSession

# Mark all tests in this file as asyncio
pytestmark = pytest.mark.asyncio

# A mock factory for our tests
async def mock_agent_factory(session_id, adapter):
    return VoiceSession(session_id, adapter)

@pytest.fixture
def adapter():
    """Provides a fresh TelnyxAdapter instance for each test."""
    return TelnyxAdapter(
        agent_factory=mock_agent_factory,
        telnyx_api_key="TEST_KEY",
        webhook_base_url="https://test.host",
    )

async def test_on_session_start_creates_session(adapter: TelnyxAdapter):
    """Verify that _on_session_start correctly creates and stores a VoiceSession."""
    assert len(adapter.active_sessions) == 0
    await adapter._on_session_start("test_session_123")
    assert len(adapter.active_sessions) == 1
    assert "test_session_123" in adapter.active_sessions
    assert isinstance(adapter.active_sessions["test_session_123"], VoiceSession)

async def test_on_audio_received_routes_to_session(adapter: TelnyxAdapter):
    """Verify that incoming audio is correctly routed to the session's handler."""
    await adapter._on_session_start("test_session_456")
    
    session = adapter.active_sessions["test_session_456"]
    # Mock the method on the specific instance
    session.handle_incoming_audio = AsyncMock()

    test_audio = b"\x01\x02\x03"
    await adapter._on_audio_received("test_session_456", test_audio)

    # Assert that the session's handler was called with the correct audio
    session.handle_incoming_audio.assert_awaited_once_with(test_audio)

@patch('telnyx.Call.hangup_async', new_callable=AsyncMock)
async def test_hangup_calls_telnyx_api(mock_hangup_api, adapter: TelnyxAdapter):
    """Verify that the adapter's hangup method calls the Telnyx SDK."""
    session_id = "test_session_789"
    await adapter.hangup(session_id)
    # The mock will fail the test if it wasn't awaited
    mock_hangup_api.assert_awaited_once()