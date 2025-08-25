# Cherish Cloud - Secure Memory Vault

## Overview
Cherish Cloud is a comprehensive secure memory vault application with AI-powered features including:
- 🔐 Secure encrypted memory storage
- 🎭 Emotion detection and analysis
- 🎤 Voice-to-text conversion
- 🧠 AI-powered intelligent memory retrieval
- 📊 Memory analytics and visualization
- 🔍 Advanced search capabilities

## Features
- **Secure Storage**: End-to-end encryption for all memories
- **Emotion Analysis**: Automatic emotion detection from text content
- **Voice Memories**: Convert voice recordings to searchable text
- **Smart Search**: AI-powered semantic search and recommendations
- **Analytics**: Visualize emotional patterns and memory trends
- **Multi-format Support**: Text, voice, images, and mixed content

## Technology Stack
- **Backend**: Python (FastAPI)
- **Database**: SQLite with encryption
- **AI/ML**: Transformers, SpeechRecognition, NLTK
- **Frontend**: HTML5, CSS3, JavaScript (Vanilla)
- **Security**: Cryptography, JWT tokens, bcrypt

## Quick Start
1. Clone the repository
2. Install dependencies: `pip install -r requirements.txt`
3. Run the application: `python main.py`
4. Open http://localhost:8000 in your browser

## Project Structure
```
CherishCloud/
├── backend/           # FastAPI backend application
├── frontend/          # Web interface
├── ai_modules/        # AI and ML components
├── database/          # Database models and migrations
├── tests/            # Test files
├── docs/             # Documentation
└── requirements.txt   # Python dependencies
```

## Security
- All memories are encrypted using AES-256
- User passwords are hashed with bcrypt
- JWT tokens for authentication
- HTTPS support for production

## License
MIT License - see LICENSE file for details
