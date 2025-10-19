# adk/integrations/telnyx.py

import base64
import json
import telnyx
import logging
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect, Header, BackgroundTasks, HTTPException
from adk.telephony.adapter import BaseTelephonyAdapter

class TelnyxAdapter(BaseTelephonyAdapter):
    """Concrete implementation of the BaseTelephonyAdapter for Telnyx."""

    def __init__(self, agent_factory, telnyx_api_key: str, webhook_base_url: str):
        logging.info(f"Initializing TelnyxAdapter with webhook base URL: {webhook_base_url}")
        super().__init__(agent_factory)
        telnyx.api_key = telnyx_api_key
        # self.telnyx_public_key = telnyx_public_key
        # Ensure base URL has no trailing slash
        self.webhook_base_url = webhook_base_url.rstrip('/')
        self.active_websockets: dict[str, WebSocket] = {}

    async def _process_call_initiated(self, event: telnyx.TelnyxObject):
        """Background task to handle answering and streaming a new call."""
        payload = event["data"]["payload"]
        call_control_id = payload["call_control_id"]
        logging.info(f"Processing call.initiated for call_control_id: {call_control_id}")
        
        try:
            call = telnyx.Call(call_control_id=call_control_id)
            await call.answer_async()
            
            ws_url = f"{self.webhook_base_url.replace('http', 'ws')}/telephony/telnyx/audio/{call_control_id}"
            logging.info(f"Responding with stream_start command to WebSocket URL: {ws_url}")
            await call.stream_start_async(ws_url=ws_url)
        except Exception as e:
            logging.error(f"Error processing call {call_control_id} in background: {e}", exc_info=True)

    def add_routes_to_app(self, app: FastAPI):
        @app.post("/telephony/telnyx/events")
        async def handle_telnyx_webhook(
            request: Request,
            background_tasks: BackgroundTasks,
            telnyx_signature_ed25519: str = Header(None),
            telnyx_timestamp: str = Header(None)
        ):
            try:
                # Per Telnyx docs, verify signature against the raw request body
                raw_body = await request.body()
                event = telnyx.Webhook.construct_event(
                    payload=raw_body,
                    sig_header=telnyx_signature_ed25519,
                    timestamp_header=telnyx_timestamp,
                    # public_key=self.telnyx_public_key,
                )
                logging.debug(f"Received Telnyx webhook event: {json.dumps(event, indent=2)}")
                event_type = event.get("data", {}).get("event_type")

                if event_type == "call.initiated":
                    background_tasks.add_task(self._process_call_initiated, event)
                else:
                    logging.info(f"Ignoring Telnyx event of type: {event_type}")
                
                # Respond immediately to Telnyx to avoid timeouts
                return {"status": "ok, processing in background"}
            except telnyx.error.SignatureVerificationError as e:
                logging.warning(f"Webhook signature verification failed: {e}")
                raise HTTPException(status_code=403, detail="Invalid signature")
            except Exception as e:
                logging.error(f"Error in Telnyx webhook: {e}", exc_info=True)
                raise HTTPException(status_code=500, detail="Internal server error")

        @app.websocket("/telephony/telnyx/audio/{call_control_id}")
        async def handle_telnyx_websocket(websocket: WebSocket, call_control_id: str):
            await websocket.accept()
            logging.info(f"WebSocket connection accepted for call_control_id: {call_control_id}")
            self.active_websockets[call_control_id] = websocket
            await self._on_session_start(call_control_id)

            try:
                while True:
                    message_str = await websocket.receive_text()
                    logging.debug(f"Received WebSocket message for {call_control_id}: {message_str}")
                    message = json.loads(message_str)
                    
                    if message.get('event') == 'media':
                        audio_b64 = message['media']['payload']
                        audio_bytes = base64.b64decode(audio_b64)
                        await self._on_audio_received(call_control_id, audio_bytes)
                    
                    elif message.get('event') == 'stop':
                        logging.info(f"Received stream stop event for {call_control_id}")
                        break
                    else:
                        logging.info(f"Ignoring WebSocket event: {message.get('event')}")
            except WebSocketDisconnect:
                logging.info(f"Telnyx WebSocket disconnected for {call_control_id}")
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
        logging.info(f"Hanging up call {session_id}")
        try:
            call = telnyx.Call(call_control_id=session_id)
            await call.hangup_async()
        except Exception as e:
            logging.error(f"Failed to hang up call {session_id}: {e}")