# adk/integrations/telnyx.py

import base64
import json
import telnyx
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from adk.telephony.adapter import BaseTelephonyAdapter

class TelnyxAdapter(BaseTelephonyAdapter):
    """Concrete implementation of the BaseTelephonyAdapter for Telnyx."""

    def __init__(self, agent_factory, telnyx_api_key: str, webhook_base_url: str):
        super().__init__(agent_factory)
        telnyx.api_key = telnyx_api_key
        # Ensure base URL has no trailing slash
        self.webhook_base_url = webhook_base_url.rstrip('/')
        self.active_websockets: dict[str, WebSocket] = {}

    def add_routes_to_app(self, app: FastAPI):
        @app.post("/telephony/telnyx/events")
        async def handle_telnyx_webhook(request: Request):
            try:
                event = await request.json()
                event_type = event.get("data", {}).get("event_type")

                if event_type == "call.initiated":
                    payload = event["data"]["payload"]
                    call_control_id = payload["call_control_id"]
                    print(f"Received call.initiated for {call_control_id}")
                    
                    call = telnyx.Call(call_control_id=call_control_id)
                    await call.answer_async()
                    
                    ws_url = f"{self.webhook_base_url.replace('http', 'ws')}/telephony/telnyx/audio/{call_control_id}"
                    print(f"Starting stream to: {ws_url}")
                    await call.stream_start_async(ws_url=ws_url)
                
                return {"status": "ok"}
            except Exception as e:
                print(f"Error in Telnyx webhook: {e}")
                return {"status": "error"}, 500

        @app.websocket("/telephony/telnyx/audio/{call_control_id}")
        async def handle_telnyx_websocket(websocket: WebSocket, call_control_id: str):
            await websocket.accept()
            self.active_websockets[call_control_id] = websocket
            await self._on_session_start(call_control_id)

            try:
                while True:
                    message_str = await websocket.receive_text()
                    message = json.loads(message_str)
                    
                    if message.get('event') == 'media':
                        audio_b64 = message['media']['payload']
                        audio_bytes = base64.b64decode(audio_b64)
                        await self._on_audio_received(call_control_id, audio_bytes)
                    
                    elif message.get('event') == 'stop':
                        print(f"Received stream stop for {call_control_id}")
                        break
            except WebSocketDisconnect:
                print(f"Telnyx WebSocket disconnected for {call_control_id}")
            finally:
                await self._on_session_end(call_control_id)
                self.active_websockets.pop(call_control_id, None)

    async def send_audio(self, session_id: str, audio_chunk: bytes):
        if websocket := self.active_websockets.get(session_id):
            audio_b64 = base64.b64encode(audio_chunk).decode('utf-8')
            # Telnyx requires the payload to be in μ-law format.
            # A real implementation would need to ensure the TTS output is converted.
            await websocket.send_json({
                "event": "media",
                # The stream_id from the 'start' event should be used here if available
                # "stream_id": stream_id,
                "media": {
                    "payload": audio_b64
                }
            })

    async def hangup(self, session_id: str):
        print(f"Hanging up call {session_id}")
        try:
            call = telnyx.Call(call_control_id=session_id)
            await call.hangup_async()
        except Exception as e:
            print(f"Failed to hang up call {session_id}: {e}")