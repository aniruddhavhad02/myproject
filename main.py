from fastapi import FastAPI, HTTPException, Depends, File, UploadFile, Form, status
from fastapi.security import HTTPBearer
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
import os
import shutil
import tempfile
import uvicorn

# Import our modules
from database import get_db, create_tables, User
from backend.auth import (
    auth_manager, get_current_active_user, validate_password,
    get_password_requirements
)
from backend.memory_service import memory_service
from ai_modules import (
    emotion_analyzer, speech_processor, voice_memory_processor,
    is_audio_file, get_supported_formats
)

# Initialize FastAPI app
app = FastAPI(
    title="Cherish Cloud API",
    description="Secure memory vault with AI-powered features",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
if not os.path.exists("frontend"):
    os.makedirs("frontend")

app.mount("/static", StaticFiles(directory="frontend"), name="static")

# Security
security = HTTPBearer()

# Create database tables on startup
@app.on_event("startup")
async def startup_event():
    create_tables()

# Pydantic models
class UserRegistration(BaseModel):
    username: str
    email: EmailStr
    password: str
    full_name: Optional[str] = None

class UserLogin(BaseModel):
    username: str
    password: str

class MemoryCreate(BaseModel):
    title: str
    content: str
    content_type: str = "text"
    memory_date: Optional[datetime] = None
    location: Optional[str] = None
    tags: Optional[List[str]] = None
    is_private: bool = True

class MemoryUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    location: Optional[str] = None
    memory_date: Optional[datetime] = None
    tags: Optional[List[str]] = None
    is_private: Optional[bool] = None
    is_archived: Optional[bool] = None

class MemorySearch(BaseModel):
    query: Optional[str] = ""
    emotion_filter: Optional[str] = None
    tag_filter: Optional[List[str]] = None
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
    content_type: Optional[str] = None
    is_archived: Optional[bool] = None
    limit: int = 50
    offset: int = 0

class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    expires_in: int

# API Routes

# Root endpoint - serve main HTML page
@app.get("/", response_class=HTMLResponse)
async def read_root():
    """Serve the main application page"""
    html_file = "frontend/index.html"
    if os.path.exists(html_file):
        return FileResponse(html_file)
    else:
        # Return a simple HTML page if frontend doesn't exist yet
        return HTMLResponse(content="""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Cherish Cloud</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 40px; background-color: #f5f5f5; }
                .container { max-width: 800px; margin: 0 auto; background-color: white; padding: 40px; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
                h1 { color: #333; text-align: center; }
                .feature { margin: 20px 0; padding: 20px; background-color: #f8f9fa; border-left: 4px solid #007bff; }
                .api-link { text-align: center; margin: 30px 0; }
                .api-link a { background-color: #007bff; color: white; padding: 12px 24px; text-decoration: none; border-radius: 4px; }
            </style>
        </head>
        <body>
            <div class="container">
                <h1>🌟 Welcome to Cherish Cloud</h1>
                <p style="text-align: center; font-size: 18px; color: #666;">Your Secure Memory Vault with AI-Powered Features</p>
                
                <div class="feature">
                    <h3>🔐 Secure Storage</h3>
                    <p>All your memories are encrypted end-to-end with AES-256 encryption</p>
                </div>
                
                <div class="feature">
                    <h3>🎭 Emotion Analysis</h3>
                    <p>AI-powered emotion detection analyzes the emotional content of your memories</p>
                </div>
                
                <div class="feature">
                    <h3>🎤 Voice to Text</h3>
                    <p>Convert voice recordings to searchable text with advanced speech recognition</p>
                </div>
                
                <div class="feature">
                    <h3>🧠 Smart Search</h3>
                    <p>Intelligent search with semantic understanding and emotion-based filtering</p>
                </div>
                
                <div class="api-link">
                    <a href="/docs">🚀 Explore API Documentation</a>
                </div>
                
                <p style="text-align: center; color: #999; margin-top: 40px;">
                    API is running and ready to use. Check the documentation above to get started.
                </p>
            </div>
        </body>
        </html>
        """, status_code=200)

# Authentication endpoints
@app.post("/api/auth/register", response_model=Dict[str, str])
async def register(user_data: UserRegistration, db: Session = Depends(get_db)):
    """Register a new user"""
    
    # Validate password
    if not validate_password(user_data.password):
        requirements = get_password_requirements()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Password does not meet requirements: {requirements}"
        )
    
    # Check if user already exists
    if db.query(User).filter(User.username == user_data.username).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already registered"
        )
    
    if db.query(User).filter(User.email == user_data.email).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Create user
    hashed_password = auth_manager.get_password_hash(user_data.password)
    
    user = User(
        username=user_data.username,
        email=user_data.email,
        password_hash=hashed_password,
        full_name=user_data.full_name
    )
    
    db.add(user)
    db.commit()
    
    return {"message": "User registered successfully", "username": user.username}

@app.post("/api/auth/login", response_model=TokenResponse)
async def login(user_credentials: UserLogin, db: Session = Depends(get_db)):
    """Authenticate user and return access token"""
    
    user = auth_manager.authenticate_user(db, user_credentials.username, user_credentials.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password"
        )
    
    access_token = auth_manager.create_access_token(data={"sub": user.username})
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "expires_in": auth_manager.token_expire_minutes * 60
    }

@app.get("/api/auth/me")
async def get_current_user_info(current_user: User = Depends(get_current_active_user)):
    """Get current user information"""
    return {
        "id": current_user.id,
        "username": current_user.username,
        "email": current_user.email,
        "full_name": current_user.full_name,
        "created_at": current_user.created_at,
        "is_active": current_user.is_active
    }

# Memory endpoints
@app.post("/api/memories")
async def create_memory(
    memory: MemoryCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Create a new memory"""
    try:
        created_memory = memory_service.create_memory(
            db=db,
            user_id=current_user.id,
            title=memory.title,
            content=memory.content,
            content_type=memory.content_type,
            memory_date=memory.memory_date,
            location=memory.location,
            tags=memory.tags,
            is_private=memory.is_private
        )
        
        return {
            "id": created_memory.id,
            "title": created_memory.title,
            "content_type": created_memory.content_type,
            "created_at": created_memory.created_at,
            "primary_emotion": created_memory.primary_emotion,
            "message": "Memory created successfully"
        }
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

@app.get("/api/memories/{memory_id}")
async def get_memory(
    memory_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get a specific memory"""
    memory = memory_service.get_memory(db, memory_id, current_user.id)
    
    if not memory:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Memory not found"
        )
    
    return memory

@app.put("/api/memories/{memory_id}")
async def update_memory(
    memory_id: str,
    updates: MemoryUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Update a memory"""
    try:
        # Convert to dict and remove None values
        update_dict = {k: v for k, v in updates.dict().items() if v is not None}
        
        updated_memory = memory_service.update_memory(
            db, memory_id, current_user.id, update_dict
        )
        
        if not updated_memory:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Memory not found"
            )
        
        return {"message": "Memory updated successfully"}
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

@app.delete("/api/memories/{memory_id}")
async def delete_memory(
    memory_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Delete a memory"""
    success = memory_service.delete_memory(db, memory_id, current_user.id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Memory not found"
        )
    
    return {"message": "Memory deleted successfully"}

@app.post("/api/memories/search")
async def search_memories(
    search: MemorySearch,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Search memories with filters"""
    results = memory_service.search_memories(
        db=db,
        user_id=current_user.id,
        query=search.query,
        emotion_filter=search.emotion_filter,
        tag_filter=search.tag_filter,
        date_from=search.date_from,
        date_to=search.date_to,
        content_type=search.content_type,
        is_archived=search.is_archived,
        limit=search.limit,
        offset=search.offset
    )
    
    return {
        "results": results,
        "count": len(results),
        "offset": search.offset,
        "limit": search.limit
    }

# Voice memory endpoints
@app.post("/api/memories/voice")
async def create_voice_memory(
    audio_file: UploadFile = File(...),
    title: str = Form(""),
    tags: Optional[str] = Form(None),
    location: Optional[str] = Form(None),
    memory_date: Optional[str] = Form(None),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Create a memory from voice recording"""
    
    # Validate file type
    if not is_audio_file(audio_file.filename):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type. Supported formats: {get_supported_formats()}"
        )
    
    try:
        # Save uploaded file temporarily
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(audio_file.filename)[1])
        shutil.copyfileobj(audio_file.file, temp_file)
        temp_file.close()
        
        # Process voice memory
        voice_result = voice_memory_processor.process_voice_memory(
            audio_file_path=temp_file.name,
            title=title
        )
        
        # Parse tags
        tag_list = []
        if tags:
            tag_list = [tag.strip() for tag in tags.split(",") if tag.strip()]
        
        # Parse memory date
        parsed_date = None
        if memory_date:
            try:
                parsed_date = datetime.fromisoformat(memory_date.replace('Z', '+00:00'))
            except:
                pass
        
        # Create memory
        created_memory = memory_service.create_memory(
            db=db,
            user_id=current_user.id,
            title=voice_result['title'] or title or "Voice Memory",
            content=voice_result['content'],
            content_type="voice",
            memory_date=parsed_date,
            location=location,
            tags=tag_list or voice_result.get('keywords', [])[:5],  # Use extracted keywords as tags
            file_path=temp_file.name
        )
        
        return {
            "id": created_memory.id,
            "title": created_memory.title,
            "transcription": voice_result['content'],
            "confidence": voice_result['transcription_confidence'],
            "primary_emotion": created_memory.primary_emotion,
            "keywords": voice_result['keywords'],
            "message": "Voice memory created successfully"
        }
        
    except Exception as e:
        # Clean up temp file
        try:
            os.unlink(temp_file.name)
        except:
            pass
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Voice processing failed: {str(e)}"
        )

# AI Analysis endpoints
@app.post("/api/ai/analyze-emotion")
async def analyze_emotion(
    text: Dict[str, str],
    current_user: User = Depends(get_current_active_user)
):
    """Analyze emotion in text"""
    if "text" not in text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Text field is required"
        )
    
    try:
        analysis = emotion_analyzer.get_emotion_insights(text["text"])
        return analysis
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Emotion analysis failed: {str(e)}"
        )

@app.post("/api/ai/transcribe-audio")
async def transcribe_audio(
    audio_file: UploadFile = File(...),
    language: str = Form("en-US"),
    current_user: User = Depends(get_current_active_user)
):
    """Transcribe audio file to text"""
    
    if not is_audio_file(audio_file.filename):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type. Supported formats: {get_supported_formats()}"
        )
    
    try:
        # Save uploaded file temporarily
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(audio_file.filename)[1])
        shutil.copyfileobj(audio_file.file, temp_file)
        temp_file.close()
        
        # Transcribe audio
        result = speech_processor.transcribe_audio_file(temp_file.name, language)
        
        # Clean up
        os.unlink(temp_file.name)
        
        return result
        
    except Exception as e:
        # Clean up temp file
        try:
            os.unlink(temp_file.name)
        except:
            pass
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Transcription failed: {str(e)}"
        )

# Statistics endpoints
@app.get("/api/statistics")
async def get_statistics(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get user memory statistics"""
    stats = memory_service.get_memory_statistics(db, current_user.id)
    return stats

# System endpoints
@app.get("/api/system/info")
async def get_system_info():
    """Get system information"""
    return {
        "app_name": "Cherish Cloud",
        "version": "1.0.0",
        "status": "running",
        "supported_audio_formats": get_supported_formats(),
        "ai_features": {
            "emotion_analysis": True,
            "speech_to_text": True,
            "semantic_search": False  # Will be implemented in smart search module
        }
    }

@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.utcnow()}

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
