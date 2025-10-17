# examples/telnyx_agent_server.py

import os
from fastapi import FastAPI
from adk.telephony.adapter import BaseTelephonyAdapter
from adk.telephony.session import VoiceSession
from adk.integrations.telnyx import TelnyxAdapter

# Load configuration from environment variables
# In a real app, use a library like Pydantic for settings management
TELNYX_API_KEY = os.environ.get("TELNYX_API_KEY")
# For local dev, use a tool like ngrok to get a public URL
# e.g., "https://your-ngrok-url.ngrok.io"
PUBLIC_WEBHOOK_URL = os.environ.get("PUBLIC_WEBHOOK_URL")

if not TELNYX_API_KEY or not PUBLIC_WEBHOOK_URL:
    raise ValueError("TELNYX_API_KEY and PUBLIC_WEBHOOK_URL must be set as environment variables.")

# --- Application Setup ---

app = FastAPI(
    title="ADK Telephony Agent Server",
    description="A reference implementation using the TelnyxAdapter."
)

# 1. Define the Agent Factory
async def create_agent_session(session_id: str, adapter: BaseTelephonyAdapter) -> VoiceSession:
    """This function is called by the adapter to create a new AI session for each call."""
    return VoiceSession(session_id, adapter)

# 2. Configure and Instantiate the Adapter
telnyx_adapter = TelnyxAdapter(
    agent_factory=create_agent_session,
    telnyx_api_key=TELNYX_API_KEY,
    webhook_base_url=PUBLIC_WEBHOOK_URL
)

# 3. Add the Provider's Routes to the App
telnyx_adapter.add_routes_to_app(app)

@app.get("/health", tags=["System"])
def health_check():
    """Simple health check endpoint."""
    return {"status": "ok", "adapter": "Telnyx"}

# To run this server:
# 1. Install dependencies: `pip install "adk-telephony[telnyx]"`
# 2. Set environment variables: `export TELNYX_API_KEY=...` and `export PUBLIC_WEBHOOK_URL=...`
# 3. Run with uvicorn: `uvicorn examples.telnyx_agent_server:app --reload`