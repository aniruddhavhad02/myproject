from sqlalchemy import Column, Integer, String, Text, DateTime, Float, Boolean, ForeignKey, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    username = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(100), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(100))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_active = Column(Boolean, default=True)
    
    # Relationships
    memories = relationship("Memory", back_populates="user", cascade="all, delete-orphan")
    tags = relationship("Tag", back_populates="user", cascade="all, delete-orphan")

class Memory(Base):
    __tablename__ = "memories"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    title = Column(String(200), nullable=False)
    content = Column(Text)  # Encrypted content
    content_type = Column(String(20), default="text")  # text, voice, image, mixed
    original_content = Column(Text)  # For voice-to-text original
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    memory_date = Column(DateTime, default=datetime.utcnow)  # When the memory occurred
    location = Column(String(200))
    
    # AI Analysis
    primary_emotion = Column(String(50))
    emotion_scores = Column(JSON)  # {"joy": 0.8, "sadness": 0.2, ...}
    keywords = Column(JSON)  # Extracted keywords
    summary = Column(Text)  # AI-generated summary
    
    # Privacy and sharing
    is_private = Column(Boolean, default=True)
    is_archived = Column(Boolean, default=False)
    
    # File attachments
    file_path = Column(String(500))
    file_type = Column(String(50))
    file_size = Column(Integer)
    
    # Relationships
    user = relationship("User", back_populates="memories")
    emotions = relationship("EmotionAnalysis", back_populates="memory", cascade="all, delete-orphan")
    memory_tags = relationship("MemoryTag", back_populates="memory", cascade="all, delete-orphan")

class EmotionAnalysis(Base):
    __tablename__ = "emotion_analysis"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    memory_id = Column(String, ForeignKey("memories.id"), nullable=False)
    
    # Primary emotions (Plutchik's 8 basic emotions)
    joy = Column(Float, default=0.0)
    sadness = Column(Float, default=0.0)
    anger = Column(Float, default=0.0)
    fear = Column(Float, default=0.0)
    trust = Column(Float, default=0.0)
    disgust = Column(Float, default=0.0)
    surprise = Column(Float, default=0.0)
    anticipation = Column(Float, default=0.0)
    
    # Additional metrics
    polarity = Column(Float, default=0.0)  # -1 to 1 (negative to positive)
    subjectivity = Column(Float, default=0.0)  # 0 to 1 (objective to subjective)
    intensity = Column(Float, default=0.0)  # Overall emotional intensity
    
    # Analysis metadata
    model_used = Column(String(100))
    confidence_score = Column(Float, default=0.0)
    analyzed_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    memory = relationship("Memory", back_populates="emotions")

class Tag(Base):
    __tablename__ = "tags"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    name = Column(String(50), nullable=False)
    color = Column(String(7), default="#3498db")  # Hex color code
    description = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="tags")
    memory_tags = relationship("MemoryTag", back_populates="tag", cascade="all, delete-orphan")

class MemoryTag(Base):
    __tablename__ = "memory_tags"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    memory_id = Column(String, ForeignKey("memories.id"), nullable=False)
    tag_id = Column(String, ForeignKey("tags.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    memory = relationship("Memory", back_populates="memory_tags")
    tag = relationship("Tag", back_populates="memory_tags")

class SearchHistory(Base):
    __tablename__ = "search_history"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    query = Column(String(500), nullable=False)
    search_type = Column(String(50), default="text")  # text, emotion, semantic, date
    results_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

class UserSession(Base):
    __tablename__ = "user_sessions"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    session_token = Column(String(255), nullable=False, unique=True)
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    is_active = Column(Boolean, default=True)
    user_agent = Column(String(500))
    ip_address = Column(String(45))

class AIModel(Base):
    __tablename__ = "ai_models"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(100), nullable=False)
    model_type = Column(String(50), nullable=False)  # emotion, speech, embedding
    version = Column(String(20))
    config = Column(JSON)  # Model configuration
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
