# ADK Telephony Integration Kit

The Telephony Integration Kit for the Google Agent Development Kit (ADK). This project provides a pluggable framework for connecting Google ADK voice agents to the Public Switched Telephone Network (PSTN) via modern Communications Platforms as a Service (CPaaS).

This allows you to build sophisticated, low-latency, streaming voice agents that users can interact with by dialing a standard phone number.

## Features

- **Provider-Agnostic Architecture:** A clean abstraction layer allows you to write your agent logic once and connect to any supported provider.
- **Extensible:** Easily add new telephony providers by implementing a simple `BaseTelephonyAdapter` interface.
- **Low-Latency Streaming:** Designed for real-time, bi-directional audio streaming required for natural conversational AI.
- **Developer-Friendly:** Includes a runnable FastAPI example to get you started in minutes.

## Installation

The core framework has minimal dependencies. You must install the specific "extra" for the provider you wish to use.

```bash
# Install the core library and the Telnyx adapter
pip install "adk-telephony[telnyx]"

# Install the core library and the Twilio adapter (when available)
pip install "adk-telephony[twilio]"

# Install development dependencies for testing
pip install "adk-telephony[dev]"