# adk/telephony/adapter.py

from abc import ABC, abstractmethod
from typing import Callable, Awaitable, Any

# Forward reference for type hinting
class VoiceSession:
    pass

class BaseTelephonyAdapter(ABC):
    """
    Abstract interface for telephony providers to connect to an ADK Agent.

    This class is responsible for handling provider-specific protocols (like Webhooks
    and WebSockets) and translating them into a unified, session-based interaction
    with the core ADK agent.
    """

    def __init__(self, agent_factory: Callable[[str, 'BaseTelephonyAdapter'], Awaitable[VoiceSession]]):
        """
        Initializes the adapter.
        
        Args:
            agent_factory: An async function that takes a session_id and the adapter
                           instance, and returns a new VoiceSession.
        """
        self.agent_factory = agent_factory
        self.active_sessions: dict[str, VoiceSession] = {}

    @abstractmethod
    def add_routes_to_app(self, app: Any):
        """
        Adds the necessary provider-specific HTTP and WebSocket routes to a web app
        instance (e.g., FastAPI, AIOHTTP).
        """
        pass

    @abstractmethod
    async def send_audio(self, session_id: str, audio_chunk: bytes):
        """Sends a chunk of audio back to the caller for a given session."""
        pass

    @abstractmethod
    async def hangup(self, session_id: str):
        """Terminates a call."""
        pass

    # --- Internal helper methods for managing the session lifecycle ---

    async def _on_session_start(self, session_id: str):
        if session_id in self.active_sessions:
            print(f"Warning: Session {session_id} already exists.")
            return
        print(f"Starting new session: {session_id}")
        session = await self.agent_factory(session_id, self)
        self.active_sessions[session_id] = session

    async def _on_audio_received(self, session_id: str, audio_chunk: bytes):
        if session := self.active_sessions.get(session_id):
            await session.handle_incoming_audio(audio_chunk)
        else:
            print(f"Warning: Received audio for unknown session {session_id}")

    async def _on_session_end(self, session_id: str):
        print(f"Ending session: {session_id}")
        if session := self.active_sessions.pop(session_id, None):
            await session.on_hangup()