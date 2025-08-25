from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc, asc
from typing import List, Dict, Optional, Union, Tuple
from datetime import datetime, timedelta
import uuid
import json
import os

from database import (
    Memory, EmotionAnalysis, User, Tag, MemoryTag, 
    SearchHistory, get_db_context
)
from backend.encryption import secure_storage, encryption_manager
from ai_modules import emotion_analyzer, voice_memory_processor
import logging

class MemoryService:
    """Service for managing memory operations with encryption and AI analysis"""
    
    def __init__(self):
        self.secure_storage = secure_storage
        self.emotion_analyzer = emotion_analyzer
        self.voice_processor = voice_memory_processor
    
    def create_memory(
        self,
        db: Session,
        user_id: str,
        title: str,
        content: str,
        content_type: str = "text",
        memory_date: Optional[datetime] = None,
        location: Optional[str] = None,
        tags: Optional[List[str]] = None,
        file_path: Optional[str] = None,
        is_private: bool = True
    ) -> Memory:
        """Create a new memory with encryption and AI analysis"""
        
        try:
            # Encrypt content
            encrypted_content = self.secure_storage.store_memory_content(content, user_id)
            
            # Analyze emotions if content is text-based
            emotion_data = None
            if content_type in ["text", "voice"] and content.strip():
                emotion_analysis = self.emotion_analyzer.analyze_emotion(content)
                emotion_data = emotion_analysis
            
            # Create memory record
            memory = Memory(
                user_id=user_id,
                title=title,
                content=encrypted_content,
                content_type=content_type,
                memory_date=memory_date or datetime.utcnow(),
                location=location,
                is_private=is_private,
                file_path=file_path
            )
            
            # Add AI analysis data
            if emotion_data:
                memory.primary_emotion = emotion_data['primary_emotion']
                memory.emotion_scores = emotion_data['emotions']
                
                # Extract keywords (simple implementation)
                if content:
                    keywords = self._extract_keywords(content)
                    memory.keywords = keywords
                
                # Generate summary for long content
                if len(content) > 500:
                    memory.summary = self._generate_summary(content)
            
            # Save memory
            db.add(memory)
            db.flush()  # Get the ID
            
            # Create detailed emotion analysis record
            if emotion_data:
                emotion_record = EmotionAnalysis(
                    memory_id=memory.id,
                    joy=emotion_data['emotions'].get('joy', 0.0),
                    sadness=emotion_data['emotions'].get('sadness', 0.0),
                    anger=emotion_data['emotions'].get('anger', 0.0),
                    fear=emotion_data['emotions'].get('fear', 0.0),
                    trust=emotion_data['emotions'].get('trust', 0.0),
                    disgust=emotion_data['emotions'].get('disgust', 0.0),
                    surprise=emotion_data['emotions'].get('surprise', 0.0),
                    anticipation=emotion_data['emotions'].get('anticipation', 0.0),
                    polarity=emotion_data['polarity'],
                    subjectivity=emotion_data['subjectivity'],
                    intensity=emotion_data['intensity'],
                    model_used=emotion_data.get('analysis_metadata', {}).get('model_used', 'unknown'),
                    confidence_score=emotion_data['confidence_score']
                )
                db.add(emotion_record)
            
            # Add tags
            if tags:
                self._add_tags_to_memory(db, memory.id, user_id, tags)
            
            db.commit()
            return memory
            
        except Exception as e:
            db.rollback()
            logging.error(f"Failed to create memory: {e}")
            raise ValueError(f"Memory creation failed: {str(e)}")
    
    def get_memory(self, db: Session, memory_id: str, user_id: str) -> Optional[Dict]:
        """Retrieve and decrypt a memory"""
        try:
            memory = db.query(Memory).filter(
                and_(Memory.id == memory_id, Memory.user_id == user_id)
            ).first()
            
            if not memory:
                return None
            
            # Decrypt content
            try:
                decrypted_content = self.secure_storage.retrieve_memory_content(
                    memory.content, user_id
                )
            except Exception as e:
                logging.error(f"Failed to decrypt memory content: {e}")
                decrypted_content = "[Content could not be decrypted]"
            
            # Get emotion analysis
            emotion_analysis = db.query(EmotionAnalysis).filter(
                EmotionAnalysis.memory_id == memory_id
            ).first()
            
            # Get tags
            tags = self._get_memory_tags(db, memory_id)
            
            return {
                'id': memory.id,
                'title': memory.title,
                'content': decrypted_content,
                'content_type': memory.content_type,
                'created_at': memory.created_at,
                'updated_at': memory.updated_at,
                'memory_date': memory.memory_date,
                'location': memory.location,
                'primary_emotion': memory.primary_emotion,
                'emotion_scores': memory.emotion_scores,
                'keywords': memory.keywords,
                'summary': memory.summary,
                'is_private': memory.is_private,
                'is_archived': memory.is_archived,
                'file_path': memory.file_path,
                'file_type': memory.file_type,
                'file_size': memory.file_size,
                'tags': tags,
                'emotion_analysis': self._format_emotion_analysis(emotion_analysis) if emotion_analysis else None
            }
            
        except Exception as e:
            logging.error(f"Failed to retrieve memory: {e}")
            return None
    
    def update_memory(
        self,
        db: Session,
        memory_id: str,
        user_id: str,
        updates: Dict
    ) -> Optional[Memory]:
        """Update an existing memory"""
        try:
            memory = db.query(Memory).filter(
                and_(Memory.id == memory_id, Memory.user_id == user_id)
            ).first()
            
            if not memory:
                return None
            
            # Update basic fields
            for field in ['title', 'location', 'memory_date', 'is_private', 'is_archived']:
                if field in updates:
                    setattr(memory, field, updates[field])
            
            # Handle content update
            if 'content' in updates:
                new_content = updates['content']
                
                # Re-encrypt content
                encrypted_content = self.secure_storage.store_memory_content(new_content, user_id)
                memory.content = encrypted_content
                
                # Re-analyze emotions
                if new_content.strip():
                    emotion_analysis = self.emotion_analyzer.analyze_emotion(new_content)
                    memory.primary_emotion = emotion_analysis['primary_emotion']
                    memory.emotion_scores = emotion_analysis['emotions']
                    memory.keywords = self._extract_keywords(new_content)
                    
                    if len(new_content) > 500:
                        memory.summary = self._generate_summary(new_content)
                    
                    # Update emotion analysis record
                    emotion_record = db.query(EmotionAnalysis).filter(
                        EmotionAnalysis.memory_id == memory_id
                    ).first()
                    
                    if emotion_record:
                        self._update_emotion_record(emotion_record, emotion_analysis)
                    else:
                        # Create new emotion record
                        emotion_record = self._create_emotion_record(memory_id, emotion_analysis)
                        db.add(emotion_record)
            
            # Handle tags update
            if 'tags' in updates:
                # Remove existing tags
                db.query(MemoryTag).filter(MemoryTag.memory_id == memory_id).delete()
                
                # Add new tags
                if updates['tags']:
                    self._add_tags_to_memory(db, memory_id, user_id, updates['tags'])
            
            memory.updated_at = datetime.utcnow()
            db.commit()
            return memory
            
        except Exception as e:
            db.rollback()
            logging.error(f"Failed to update memory: {e}")
            raise ValueError(f"Memory update failed: {str(e)}")
    
    def delete_memory(self, db: Session, memory_id: str, user_id: str) -> bool:
        """Delete a memory and its associated data"""
        try:
            memory = db.query(Memory).filter(
                and_(Memory.id == memory_id, Memory.user_id == user_id)
            ).first()
            
            if not memory:
                return False
            
            # Delete associated file if exists
            if memory.file_path and os.path.exists(memory.file_path):
                try:
                    os.unlink(memory.file_path)
                except Exception as e:
                    logging.warning(f"Could not delete file {memory.file_path}: {e}")
            
            # Delete memory (cascading will handle emotion analysis and tags)
            db.delete(memory)
            db.commit()
            
            return True
            
        except Exception as e:
            db.rollback()
            logging.error(f"Failed to delete memory: {e}")
            return False
    
    def search_memories(
        self,
        db: Session,
        user_id: str,
        query: str = "",
        emotion_filter: Optional[str] = None,
        tag_filter: Optional[List[str]] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
        content_type: Optional[str] = None,
        is_archived: Optional[bool] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[Dict]:
        """Search memories with various filters"""
        try:
            base_query = db.query(Memory).filter(Memory.user_id == user_id)
            
            # Apply filters
            if emotion_filter:
                base_query = base_query.filter(Memory.primary_emotion == emotion_filter)
            
            if content_type:
                base_query = base_query.filter(Memory.content_type == content_type)
            
            if is_archived is not None:
                base_query = base_query.filter(Memory.is_archived == is_archived)
            
            if date_from:
                base_query = base_query.filter(Memory.memory_date >= date_from)
            
            if date_to:
                base_query = base_query.filter(Memory.memory_date <= date_to)
            
            # Tag filter
            if tag_filter:
                tag_subquery = db.query(MemoryTag.memory_id).join(Tag).filter(
                    and_(Tag.user_id == user_id, Tag.name.in_(tag_filter))
                ).subquery()
                base_query = base_query.filter(Memory.id.in_(tag_subquery))
            
            # Text search
            if query.strip():
                # Log search
                search_record = SearchHistory(
                    user_id=user_id,
                    query=query,
                    search_type="text"
                )
                db.add(search_record)
                
                # Simple text search (can be enhanced with full-text search)
                base_query = base_query.filter(
                    or_(
                        Memory.title.contains(query),
                        Memory.summary.contains(query) if Memory.summary else False
                    )
                )
            
            # Order by relevance/date
            base_query = base_query.order_by(desc(Memory.memory_date))
            
            # Pagination
            memories = base_query.offset(offset).limit(limit).all()
            
            # Format results
            results = []
            for memory in memories:
                try:
                    decrypted_content = self.secure_storage.retrieve_memory_content(
                        memory.content, user_id
                    )
                    # Truncate content for search results
                    if len(decrypted_content) > 200:
                        decrypted_content = decrypted_content[:200] + "..."
                except:
                    decrypted_content = "[Content unavailable]"
                
                tags = self._get_memory_tags(db, memory.id)
                
                results.append({
                    'id': memory.id,
                    'title': memory.title,
                    'content': decrypted_content,
                    'content_type': memory.content_type,
                    'created_at': memory.created_at,
                    'memory_date': memory.memory_date,
                    'primary_emotion': memory.primary_emotion,
                    'keywords': memory.keywords,
                    'location': memory.location,
                    'is_archived': memory.is_archived,
                    'tags': tags
                })
            
            db.commit()  # Commit search history
            return results
            
        except Exception as e:
            logging.error(f"Memory search failed: {e}")
            return []
    
    def get_memory_statistics(self, db: Session, user_id: str) -> Dict:
        """Get memory statistics for a user"""
        try:
            base_query = db.query(Memory).filter(Memory.user_id == user_id)
            
            total_memories = base_query.count()
            text_memories = base_query.filter(Memory.content_type == "text").count()
            voice_memories = base_query.filter(Memory.content_type == "voice").count()
            archived_memories = base_query.filter(Memory.is_archived == True).count()
            
            # Emotion statistics
            emotion_counts = {}
            emotions_query = db.query(Memory.primary_emotion).filter(
                and_(Memory.user_id == user_id, Memory.primary_emotion.isnot(None))
            ).all()
            
            for (emotion,) in emotions_query:
                emotion_counts[emotion] = emotion_counts.get(emotion, 0) + 1
            
            # Recent activity
            week_ago = datetime.utcnow() - timedelta(days=7)
            recent_memories = base_query.filter(Memory.created_at >= week_ago).count()
            
            return {
                'total_memories': total_memories,
                'text_memories': text_memories,
                'voice_memories': voice_memories,
                'archived_memories': archived_memories,
                'active_memories': total_memories - archived_memories,
                'emotion_distribution': emotion_counts,
                'recent_memories_week': recent_memories,
                'average_emotions': self._calculate_average_emotions(db, user_id)
            }
            
        except Exception as e:
            logging.error(f"Failed to get memory statistics: {e}")
            return {}
    
    def _extract_keywords(self, content: str, max_keywords: int = 10) -> List[str]:
        """Extract keywords from content (simple implementation)"""
        # This is a simple implementation - can be enhanced with NLP libraries
        words = content.lower().split()
        
        # Remove common stop words
        stop_words = {
            'i', 'me', 'my', 'myself', 'we', 'our', 'ours', 'ourselves', 'you', 'your', 'yours',
            'the', 'a', 'an', 'and', 'but', 'or', 'for', 'nor', 'on', 'at', 'to', 'from', 'up',
            'by', 'of', 'as', 'is', 'was', 'are', 'were', 'been', 'be', 'have', 'has', 'had',
            'do', 'does', 'did', 'will', 'would', 'could', 'should', 'may', 'might', 'must',
            'this', 'that', 'these', 'those', 'what', 'which', 'who', 'when', 'where', 'why',
            'how', 'in', 'with', 'about'
        }
        
        keywords = []
        for word in words:
            clean_word = ''.join(char for char in word if char.isalnum())
            if (len(clean_word) > 2 and 
                clean_word not in stop_words and 
                clean_word not in keywords):
                keywords.append(clean_word)
        
        return keywords[:max_keywords]
    
    def _generate_summary(self, content: str, max_sentences: int = 2) -> str:
        """Generate a simple summary (can be enhanced with NLP)"""
        sentences = content.split('.')
        # Take first few sentences as summary
        summary_sentences = sentences[:max_sentences]
        summary = '. '.join(sentence.strip() for sentence in summary_sentences if sentence.strip())
        return summary + '.' if summary and not summary.endswith('.') else summary
    
    def _add_tags_to_memory(self, db: Session, memory_id: str, user_id: str, tag_names: List[str]):
        """Add tags to a memory"""
        for tag_name in tag_names:
            # Get or create tag
            tag = db.query(Tag).filter(
                and_(Tag.user_id == user_id, Tag.name == tag_name)
            ).first()
            
            if not tag:
                tag = Tag(user_id=user_id, name=tag_name)
                db.add(tag)
                db.flush()
            
            # Create memory-tag relationship
            memory_tag = MemoryTag(memory_id=memory_id, tag_id=tag.id)
            db.add(memory_tag)
    
    def _get_memory_tags(self, db: Session, memory_id: str) -> List[str]:
        """Get tags for a memory"""
        tags = db.query(Tag.name).join(MemoryTag).filter(
            MemoryTag.memory_id == memory_id
        ).all()
        
        return [tag.name for tag in tags]
    
    def _format_emotion_analysis(self, emotion_record: EmotionAnalysis) -> Dict:
        """Format emotion analysis record for API response"""
        return {
            'joy': emotion_record.joy,
            'sadness': emotion_record.sadness,
            'anger': emotion_record.anger,
            'fear': emotion_record.fear,
            'trust': emotion_record.trust,
            'disgust': emotion_record.disgust,
            'surprise': emotion_record.surprise,
            'anticipation': emotion_record.anticipation,
            'polarity': emotion_record.polarity,
            'subjectivity': emotion_record.subjectivity,
            'intensity': emotion_record.intensity,
            'confidence_score': emotion_record.confidence_score,
            'analyzed_at': emotion_record.analyzed_at
        }
    
    def _update_emotion_record(self, emotion_record: EmotionAnalysis, emotion_data: Dict):
        """Update emotion analysis record"""
        emotion_record.joy = emotion_data['emotions'].get('joy', 0.0)
        emotion_record.sadness = emotion_data['emotions'].get('sadness', 0.0)
        emotion_record.anger = emotion_data['emotions'].get('anger', 0.0)
        emotion_record.fear = emotion_data['emotions'].get('fear', 0.0)
        emotion_record.trust = emotion_data['emotions'].get('trust', 0.0)
        emotion_record.disgust = emotion_data['emotions'].get('disgust', 0.0)
        emotion_record.surprise = emotion_data['emotions'].get('surprise', 0.0)
        emotion_record.anticipation = emotion_data['emotions'].get('anticipation', 0.0)
        emotion_record.polarity = emotion_data['polarity']
        emotion_record.subjectivity = emotion_data['subjectivity']
        emotion_record.intensity = emotion_data['intensity']
        emotion_record.confidence_score = emotion_data['confidence_score']
        emotion_record.analyzed_at = datetime.utcnow()
    
    def _create_emotion_record(self, memory_id: str, emotion_data: Dict) -> EmotionAnalysis:
        """Create new emotion analysis record"""
        return EmotionAnalysis(
            memory_id=memory_id,
            joy=emotion_data['emotions'].get('joy', 0.0),
            sadness=emotion_data['emotions'].get('sadness', 0.0),
            anger=emotion_data['emotions'].get('anger', 0.0),
            fear=emotion_data['emotions'].get('fear', 0.0),
            trust=emotion_data['emotions'].get('trust', 0.0),
            disgust=emotion_data['emotions'].get('disgust', 0.0),
            surprise=emotion_data['emotions'].get('surprise', 0.0),
            anticipation=emotion_data['emotions'].get('anticipation', 0.0),
            polarity=emotion_data['polarity'],
            subjectivity=emotion_data['subjectivity'],
            intensity=emotion_data['intensity'],
            model_used=emotion_data.get('analysis_metadata', {}).get('model_used', 'unknown'),
            confidence_score=emotion_data['confidence_score']
        )
    
    def _calculate_average_emotions(self, db: Session, user_id: str) -> Dict[str, float]:
        """Calculate average emotion scores for user's memories"""
        try:
            emotion_analyses = db.query(EmotionAnalysis).join(Memory).filter(
                Memory.user_id == user_id
            ).all()
            
            if not emotion_analyses:
                return {}
            
            emotions = ['joy', 'sadness', 'anger', 'fear', 'trust', 'disgust', 'surprise', 'anticipation']
            averages = {}
            
            for emotion in emotions:
                scores = [getattr(analysis, emotion) for analysis in emotion_analyses]
                averages[emotion] = sum(scores) / len(scores) if scores else 0.0
            
            return averages
            
        except Exception as e:
            logging.error(f"Failed to calculate average emotions: {e}")
            return {}

# Global memory service instance
memory_service = MemoryService()
