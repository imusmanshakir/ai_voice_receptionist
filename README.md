cat << 'EOF' > README.md
# Gemini SIP Voice Receptionist

A real-time AI voice receptionist that answers incoming phone calls, understands callers, and replies back with natural speech. Built by bridging a self-hosted Asterisk PBX server with the Gemini Live API via FastAPI.

## Tech Stack

- **Asterisk:** Self-hosted telephone server (PBX) handling SIP routing and call management.
- **Linphone:** Free SIP softphone app used on smartphones for testing and placing/receiving calls.
- **Gemini Live:** Real-time multimodal AI model that listens to caller audio and responds with low-latency speech.
- **FastAPI:** High-performance Python backend bridging audio streams between Asterisk and Gemini Live.
- **React + Tailwind CSS:** Web-based management dashboard for monitoring calls and configuring the receptionist.

## Architecture Overview

```text
[Linphone / Caller] <--(SIP/RTP)--> [Asterisk PBX] <--(Audio Stream)--> [FastAPI Bridge] <--(WebSockets)--> [Gemini Live API]
                                                                               |
                                                                      [React Dashboard]
```

## Setup & Installation

### 1. Backend (FastAPI)
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Environment Variables
Create a `.env` file in the root directory and add your API credentials:
```env
GEMINI_API_KEY=your_api_key_here
```

### 3. Frontend (React + Tailwind)
```bash
cd frontend
npm install
npm run dev
```
EOF
