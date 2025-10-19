# adk/telephony/session.py

from adk.telephony.adapter import BaseTelephonyAdapter
from typing import Callable, Awaitable
import asyncio

# This is a placeholder for the real Google ADK Agent
class PlaceholderADKAgent:
    """A mock ADK agent to demonstrate the flow."""
    def __init__(self, on_audio_output: Callable[[bytes], Awaitable[None]]):
        self.on_audio_output = on_audio_output
        print("ADK Agent Initialized.")

    async def process_audio_input(self, audio_chunk: bytes):
        # In a real scenario, this would stream to STT -> Gemini Live -> TTS
        print(f"Agent received {len(audio_chunk)} bytes of audio.")
        # Simulate processing and generating a response.
        await asyncio.sleep(0.5) # Simulate LLM latency
        response_audio = b"<simulated_wav_bytes_for_hello_world>"
        await self.on_audio_output(response_audio)

    async def on_hangup(self):
        print("ADK Agent conversation ended.")


class VoiceSession:
    """
    Represents the AI logic for a single, active phone call.
    This class is provider-agnostic.
    """

    def __init__(self, session_id: str, adapter: BaseTelephonyAdapter):
        self.session_id = session_id
        self._adapter = adapter
        self.agent = PlaceholderADKAgent(
            on_audio_output=self.send_audio_to_caller
        )

    async def handle_incoming_audio(self, audio_chunk: bytes):
        """Receives audio from the adapter and forwards it to the ADK agent."""
        await self.agent.process_audio_input(audio_chunk)

    async def send_audio_to_caller(self, audio_chunk: bytes):
        """Callback for the ADK agent to send synthesized audio back to the caller."""
        await self._adapter.send_audio(self.session_id, audio_chunk)

    async def on_hangup(self):
        """Called when the call is terminated by the adapter."""
        await self.agent.on_hangup()
        print(f"Cleaned up agent for session {self.session_id}")