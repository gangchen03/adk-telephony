# examples/telnyx_agent_server.py

import logging
from fastapi import FastAPI, Request
from pydantic_settings import BaseSettings, SettingsConfigDict
from adk.telephony.adapter import BaseTelephonyAdapter
from adk.telephony.session import VoiceSession
from adk.integrations.telnyx_adapter import TelnyxAdapter

class AppSettings(BaseSettings):
    """Loads and validates application settings from environment variables."""
    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', extra='ignore')

    TELNYX_API_KEY: str
    # For local dev, use a tool like ngrok or cloudflared to get a public URL
    # e.g., "https://your-tunnel-url.trycloudflare.com"
    PUBLIC_WEBHOOK_URL: str

settings = AppSettings()

# --- Application Setup ---

app = FastAPI(
    title="ADK Telephony Agent Server",
    description="A reference implementation using the TelnyxAdapter."
)

@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Middleware to log every incoming request for debugging purposes."""
    logging.info(f"--> Incoming Request: {request.method} {request.url.path}")
    try:
        response = await call_next(request)
        logging.info(f"<-- Response Status: {response.status_code}")
        return response
    except Exception as e:
        logging.error(f"!!! Error processing request {request.url.path}: {e}", exc_info=True)
        raise

# 1. Define the Agent Factory
async def create_agent_session(session_id: str, adapter: BaseTelephonyAdapter) -> VoiceSession:
    """This function is called by the adapter to create a new AI session for each call."""
    return VoiceSession(session_id, adapter)

# 2. Configure and Instantiate the Adapter
telnyx_adapter = TelnyxAdapter(
    agent_factory=create_agent_session,
    telnyx_api_key=settings.TELNYX_API_KEY,
    webhook_base_url=settings.PUBLIC_WEBHOOK_URL
)

# 3. Add the Provider's Routes to the App
telnyx_adapter.add_routes_to_app(app)

@app.get("/health", tags=["System"])
def health_check():
    """Simple health check endpoint."""
    return {"status": "ok", "adapter": "Telnyx"}

if __name__ == "__main__":
    import uvicorn

    # This block allows the server to be run directly with `python examples/telnyx_agent_server.py`
    # It's a common pattern for making applications easier to run and debug.
    print("Starting ADK Telephony Server for Telnyx...")
    print("-" * 30)
    print(f"  Telnyx API Key loaded: {'Yes' if settings.TELNYX_API_KEY else 'No'}")
    print(f"  Public Webhook URL: {settings.PUBLIC_WEBHOOK_URL}")
    print("-" * 30)
    
    # For production, you might want to remove `reload=True` and set `host` and `port`
    # via environment variables as well.
    
    # Configure logging to show DEBUG level messages
    logging.basicConfig(level=logging.DEBUG, format='%(asctime)s - %(levelname)s - %(message)s')

    uvicorn.run("examples.telnyx_agent_server:app", host="0.0.0.0", port=8000, reload=True)