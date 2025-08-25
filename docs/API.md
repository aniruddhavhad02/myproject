# Cherish Cloud API Documentation

## Overview
The Cherish Cloud API provides endpoints for managing secure memories with AI-powered features including emotion detection and voice-to-text conversion.

**Base URL:** `http://localhost:8000/api`

**Authentication:** Bearer token (JWT)

## Authentication

### Register User
```
POST /auth/register
```

**Body:**
```json
{
  "username": "string",
  "email": "string",
  "password": "string",
  "full_name": "string" (optional)
}
```

**Response:**
```json
{
  "message": "User registered successfully",
  "username": "string"
}
```

### Login
```
POST /auth/login
```

**Body:**
```json
{
  "username": "string",
  "password": "string"
}
```

**Response:**
```json
{
  "access_token": "string",
  "token_type": "bearer",
  "expires_in": 1800
}
```

### Get Current User
```
GET /auth/me
```

**Headers:** `Authorization: Bearer <token>`

**Response:**
```json
{
  "id": "string",
  "username": "string", 
  "email": "string",
  "full_name": "string",
  "created_at": "2024-01-01T00:00:00",
  "is_active": true
}
```

## Memories

### Create Memory
```
POST /memories
```

**Headers:** `Authorization: Bearer <token>`

**Body:**
```json
{
  "title": "string",
  "content": "string",
  "content_type": "text",
  "memory_date": "2024-01-01T00:00:00" (optional),
  "location": "string" (optional),
  "tags": ["string"] (optional),
  "is_private": true
}
```

**Response:**
```json
{
  "id": "string",
  "title": "string",
  "content_type": "string",
  "created_at": "2024-01-01T00:00:00",
  "primary_emotion": "joy",
  "message": "Memory created successfully"
}
```

### Get Memory
```
GET /memories/{memory_id}
```

**Headers:** `Authorization: Bearer <token>`

**Response:**
```json
{
  "id": "string",
  "title": "string",
  "content": "string",
  "content_type": "text",
  "created_at": "2024-01-01T00:00:00",
  "updated_at": "2024-01-01T00:00:00",
  "memory_date": "2024-01-01T00:00:00",
  "location": "string",
  "primary_emotion": "joy",
  "emotion_scores": {
    "joy": 0.8,
    "sadness": 0.1
  },
  "keywords": ["happy", "memory"],
  "summary": "string",
  "is_private": true,
  "is_archived": false,
  "tags": ["family", "vacation"],
  "emotion_analysis": {
    "joy": 0.8,
    "sadness": 0.1,
    "polarity": 0.6,
    "confidence_score": 0.9
  }
}
```

### Update Memory
```
PUT /memories/{memory_id}
```

**Headers:** `Authorization: Bearer <token>`

**Body:** (All fields optional)
```json
{
  "title": "string",
  "content": "string", 
  "location": "string",
  "memory_date": "2024-01-01T00:00:00",
  "tags": ["string"],
  "is_private": true,
  "is_archived": false
}
```

### Delete Memory
```
DELETE /memories/{memory_id}
```

**Headers:** `Authorization: Bearer <token>`

**Response:**
```json
{
  "message": "Memory deleted successfully"
}
```

### Search Memories
```
POST /memories/search
```

**Headers:** `Authorization: Bearer <token>`

**Body:**
```json
{
  "query": "string",
  "emotion_filter": "joy",
  "tag_filter": ["family"],
  "date_from": "2024-01-01T00:00:00",
  "date_to": "2024-12-31T00:00:00",
  "content_type": "text",
  "is_archived": false,
  "limit": 50,
  "offset": 0
}
```

**Response:**
```json
{
  "results": [
    {
      "id": "string",
      "title": "string",
      "content": "string",
      "primary_emotion": "joy",
      "tags": ["family"]
    }
  ],
  "count": 10,
  "offset": 0,
  "limit": 50
}
```

## Voice Memories

### Create Voice Memory
```
POST /memories/voice
```

**Headers:** `Authorization: Bearer <token>`

**Content-Type:** `multipart/form-data`

**Form Data:**
- `audio_file`: File (required) - Audio file (wav, mp3, m4a, etc.)
- `title`: string (optional)
- `tags`: string (optional) - Comma-separated tags
- `location`: string (optional)  
- `memory_date`: string (optional) - ISO datetime

**Response:**
```json
{
  "id": "string",
  "title": "string",
  "transcription": "This is what was said in the audio",
  "confidence": 0.85,
  "primary_emotion": "joy",
  "keywords": ["happy", "family"],
  "message": "Voice memory created successfully"
}
```

## AI Features

### Analyze Emotion
```
POST /ai/analyze-emotion
```

**Headers:** `Authorization: Bearer <token>`

**Body:**
```json
{
  "text": "I am feeling very happy today!"
}
```

**Response:**
```json
{
  "emotions": {
    "joy": 0.85,
    "sadness": 0.05,
    "anger": 0.02,
    "fear": 0.03,
    "surprise": 0.02,
    "disgust": 0.01,
    "trust": 0.02,
    "anticipation": 0.00
  },
  "primary_emotion": "joy",
  "intensity": 0.85,
  "polarity": 0.8,
  "subjectivity": 0.9,
  "confidence_score": 0.85,
  "insights": {
    "dominant_emotions": [["joy", 0.85]],
    "emotion_balance": "positive",
    "recommendations": ["This seems like a positive memory worth cherishing"]
  }
}
```

### Transcribe Audio
```
POST /ai/transcribe-audio
```

**Headers:** `Authorization: Bearer <token>`

**Content-Type:** `multipart/form-data`

**Form Data:**
- `audio_file`: File (required)
- `language`: string (default: "en-US")

**Response:**
```json
{
  "transcription": "This is the transcribed text",
  "confidence": 0.85,
  "engine_used": "google",
  "metadata": {
    "duration_seconds": 15.5,
    "sample_rate": 16000
  },
  "processed_at": "2024-01-01T00:00:00"
}
```

## Analytics

### Get Statistics
```
GET /statistics
```

**Headers:** `Authorization: Bearer <token>`

**Response:**
```json
{
  "total_memories": 42,
  "text_memories": 35,
  "voice_memories": 7,
  "archived_memories": 3,
  "active_memories": 39,
  "emotion_distribution": {
    "joy": 15,
    "sadness": 8,
    "trust": 12
  },
  "recent_memories_week": 5,
  "average_emotions": {
    "joy": 0.3,
    "sadness": 0.1,
    "trust": 0.25
  }
}
```

## System

### Health Check
```
GET /health
```

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-01T00:00:00"
}
```

### System Information
```
GET /system/info
```

**Response:**
```json
{
  "app_name": "Cherish Cloud",
  "version": "1.0.0",
  "status": "running",
  "supported_audio_formats": [".wav", ".mp3", ".m4a"],
  "ai_features": {
    "emotion_analysis": true,
    "speech_to_text": true,
    "semantic_search": false
  }
}
```

## Error Responses

All endpoints may return error responses in the following format:

```json
{
  "detail": "Error description"
}
```

**Common HTTP Status Codes:**
- `200` - Success
- `400` - Bad Request (validation error)
- `401` - Unauthorized (invalid or missing token)
- `403` - Forbidden (insufficient permissions)
- `404` - Not Found (resource doesn't exist)
- `422` - Unprocessable Entity (invalid data format)
- `500` - Internal Server Error

## Rate Limiting

Currently no rate limiting is implemented. In production, consider implementing rate limiting to prevent abuse.

## Security Notes

1. All memory content is encrypted before storage
2. JWT tokens expire after 30 minutes by default
3. Passwords must meet complexity requirements
4. File uploads are limited to 10MB by default
5. Only authenticated users can access memory data
