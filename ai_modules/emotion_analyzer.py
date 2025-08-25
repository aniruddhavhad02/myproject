import nltk
from textblob import TextBlob
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
import numpy as np
from typing import Dict, List, Tuple, Optional
import re
import os
from datetime import datetime
import logging

# Try to import transformers, but fall back gracefully if not available
try:
    from transformers import pipeline, AutoTokenizer, AutoModelForSequenceClassification
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False
    logging.warning("Transformers not available, using lighter emotion analysis")

# Download required NLTK data
try:
    nltk.download('punkt', quiet=True)
    nltk.download('stopwords', quiet=True)
    nltk.download('wordnet', quiet=True)
    nltk.download('vader_lexicon', quiet=True)
except:
    pass

class EmotionAnalyzer:
    """Advanced emotion analysis using multiple NLP techniques"""
    
    def __init__(self, model_name: str = "j-hartmann/emotion-english-distilroberta-base"):
        self.model_name = model_name
        self.setup_models()
        self.emotion_mappings = self._create_emotion_mappings()
        
    def setup_models(self):
        """Initialize all emotion analysis models"""
        try:
            # Hugging Face emotion classification model
            self.emotion_classifier = pipeline(
                "text-classification",
                model=self.model_name,
                tokenizer=self.model_name,
                top_k=None
            )
        except Exception as e:
            logging.warning(f"Could not load transformer model: {e}")
            self.emotion_classifier = None
        
        # VADER sentiment analyzer
        self.vader_analyzer = SentimentIntensityAnalyzer()
        
        # Initialize emotion keywords dictionary
        self.emotion_keywords = self._load_emotion_keywords()
    
    def _create_emotion_mappings(self) -> Dict[str, str]:
        """Create mappings between different emotion classification systems"""
        return {
            # Transformer model emotions to Plutchik's 8 basic emotions
            'joy': 'joy',
            'sadness': 'sadness',
            'anger': 'anger',
            'fear': 'fear',
            'surprise': 'surprise',
            'disgust': 'disgust',
            'love': 'trust',  # Map love to trust
            'optimism': 'anticipation',  # Map optimism to anticipation
            
            # Additional mappings for various models
            'happiness': 'joy',
            'excited': 'joy',
            'grateful': 'joy',
            'worried': 'fear',
            'nervous': 'fear',
            'anxious': 'fear',
            'frustrated': 'anger',
            'annoyed': 'anger',
            'depressed': 'sadness',
            'disappointed': 'sadness',
            'amazed': 'surprise',
            'shocked': 'surprise',
            'disgusted': 'disgust',
            'hopeful': 'anticipation',
            'confident': 'trust'
        }
    
    def _load_emotion_keywords(self) -> Dict[str, List[str]]:
        """Load emotion-specific keywords for keyword-based analysis"""
        return {
            'joy': ['happy', 'joyful', 'excited', 'delighted', 'cheerful', 'elated', 
                   'pleased', 'content', 'blissful', 'euphoric', 'thrilled', 'glad'],
            'sadness': ['sad', 'depressed', 'melancholy', 'sorrowful', 'gloomy', 
                       'dejected', 'disappointed', 'heartbroken', 'grief', 'mourning'],
            'anger': ['angry', 'furious', 'mad', 'irritated', 'annoyed', 'frustrated', 
                     'enraged', 'livid', 'hostile', 'resentful', 'outraged'],
            'fear': ['afraid', 'scared', 'frightened', 'terrified', 'anxious', 'worried', 
                    'nervous', 'panicked', 'apprehensive', 'uneasy', 'alarmed'],
            'surprise': ['surprised', 'amazed', 'astonished', 'shocked', 'stunned', 
                        'bewildered', 'startled', 'astounded', 'flabbergasted'],
            'disgust': ['disgusted', 'revolted', 'repulsed', 'sickened', 'nauseated', 
                       'appalled', 'horrified', 'repelled'],
            'trust': ['trust', 'confident', 'secure', 'safe', 'comfortable', 'peaceful', 
                     'calm', 'relaxed', 'serene', 'grateful', 'appreciated'],
            'anticipation': ['excited', 'eager', 'hopeful', 'optimistic', 'expecting', 
                           'looking forward', 'anticipating', 'enthusiastic']
        }
    
    def analyze_emotion(self, text: str) -> Dict:
        """Comprehensive emotion analysis of text"""
        if not text or not text.strip():
            return self._empty_analysis()
        
        text = self._preprocess_text(text)
        
        # Multiple analysis approaches
        transformer_results = self._analyze_with_transformer(text)
        vader_results = self._analyze_with_vader(text)
        textblob_results = self._analyze_with_textblob(text)
        keyword_results = self._analyze_with_keywords(text)
        
        # Combine results
        combined_results = self._combine_analyses(
            transformer_results, vader_results, textblob_results, keyword_results
        )
        
        # Add metadata
        combined_results['analysis_metadata'] = {
            'text_length': len(text),
            'word_count': len(text.split()),
            'analyzed_at': datetime.utcnow().isoformat(),
            'model_used': self.model_name,
            'methods_used': ['transformer', 'vader', 'textblob', 'keywords']
        }
        
        return combined_results
    
    def _preprocess_text(self, text: str) -> str:
        """Preprocess text for better emotion analysis"""
        # Remove URLs
        text = re.sub(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', '', text)
        
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        
        # Handle common contractions
        contractions = {
            "won't": "will not", "can't": "cannot", "n't": " not",
            "'re": " are", "'ve": " have", "'ll": " will", "'d": " would"
        }
        for contraction, expansion in contractions.items():
            text = text.replace(contraction, expansion)
        
        return text
    
    def _analyze_with_transformer(self, text: str) -> Dict:
        """Analyze emotions using transformer model"""
        if not self.emotion_classifier:
            return {}
        
        try:
            # Truncate text if too long (most models have token limits)
            max_length = 512
            if len(text) > max_length:
                text = text[:max_length]
            
            results = self.emotion_classifier(text)
            
            # Convert to Plutchik emotions
            plutchik_emotions = {}
            for result in results:
                emotion = result['label'].lower()
                score = result['score']
                
                # Map to Plutchik emotion
                mapped_emotion = self.emotion_mappings.get(emotion, emotion)
                if mapped_emotion in plutchik_emotions:
                    plutchik_emotions[mapped_emotion] = max(plutchik_emotions[mapped_emotion], score)
                else:
                    plutchik_emotions[mapped_emotion] = score
            
            return plutchik_emotions
            
        except Exception as e:
            logging.error(f"Transformer analysis failed: {e}")
            return {}
    
    def _analyze_with_vader(self, text: str) -> Dict:
        """Analyze sentiment using VADER"""
        scores = self.vader_analyzer.polarity_scores(text)
        
        # Convert VADER scores to emotion probabilities
        compound = scores['compound']
        pos = scores['pos']
        neg = scores['neg']
        neu = scores['neu']
        
        emotions = {}
        
        # Map VADER sentiment to emotions
        if compound >= 0.05:  # Positive
            emotions['joy'] = pos * 0.8
            emotions['trust'] = pos * 0.6
            if compound > 0.5:
                emotions['anticipation'] = pos * 0.4
        elif compound <= -0.05:  # Negative
            if neg > 0.5:
                emotions['anger'] = neg * 0.7
                emotions['sadness'] = neg * 0.6
            else:
                emotions['sadness'] = neg * 0.8
                emotions['fear'] = neg * 0.4
        
        return emotions
    
    def _analyze_with_textblob(self, text: str) -> Dict:
        """Analyze sentiment using TextBlob"""
        blob = TextBlob(text)
        polarity = blob.sentiment.polarity  # -1 to 1
        subjectivity = blob.sentiment.subjectivity  # 0 to 1
        
        emotions = {}
        
        # Convert polarity to emotions
        if polarity > 0.1:
            emotions['joy'] = min(polarity * 0.8, 1.0)
            if polarity > 0.5:
                emotions['trust'] = min(polarity * 0.6, 1.0)
        elif polarity < -0.1:
            emotions['sadness'] = min(abs(polarity) * 0.8, 1.0)
            if polarity < -0.5:
                emotions['anger'] = min(abs(polarity) * 0.6, 1.0)
        
        # Use subjectivity to adjust confidence
        for emotion in emotions:
            emotions[emotion] *= subjectivity
        
        return emotions
    
    def _analyze_with_keywords(self, text: str) -> Dict:
        """Analyze emotions based on keyword matching"""
        text_lower = text.lower()
        emotions = {}
        
        for emotion, keywords in self.emotion_keywords.items():
            emotion_score = 0
            keyword_count = 0
            
            for keyword in keywords:
                count = text_lower.count(keyword)
                if count > 0:
                    emotion_score += count * 0.1
                    keyword_count += 1
            
            if keyword_count > 0:
                # Normalize score based on text length and keyword frequency
                text_length = len(text.split())
                normalized_score = min((emotion_score / text_length) * 10, 1.0)
                emotions[emotion] = normalized_score
        
        return emotions
    
    def _combine_analyses(self, *analyses) -> Dict:
        """Combine multiple emotion analysis results"""
        all_emotions = ['joy', 'sadness', 'anger', 'fear', 'surprise', 'disgust', 'trust', 'anticipation']
        combined_scores = {emotion: [] for emotion in all_emotions}
        
        # Collect scores from all analyses
        for analysis in analyses:
            for emotion in all_emotions:
                if emotion in analysis:
                    combined_scores[emotion].append(analysis[emotion])
        
        # Calculate final scores using weighted average
        final_emotions = {}
        weights = [0.4, 0.25, 0.2, 0.15]  # transformer, vader, textblob, keywords
        
        for emotion in all_emotions:
            scores = combined_scores[emotion]
            if scores:
                # Weighted average based on available scores
                weighted_sum = sum(score * weights[i % len(weights)] for i, score in enumerate(scores))
                weight_sum = sum(weights[i % len(weights)] for i in range(len(scores)))
                final_emotions[emotion] = weighted_sum / weight_sum if weight_sum > 0 else 0
            else:
                final_emotions[emotion] = 0.0
        
        # Determine primary emotion and overall metrics
        primary_emotion = max(final_emotions, key=final_emotions.get)
        intensity = max(final_emotions.values())
        
        # Calculate polarity and subjectivity approximations
        positive_emotions = final_emotions['joy'] + final_emotions['trust'] + final_emotions['surprise'] + final_emotions['anticipation']
        negative_emotions = final_emotions['sadness'] + final_emotions['anger'] + final_emotions['fear'] + final_emotions['disgust']
        
        polarity = (positive_emotions - negative_emotions) / (positive_emotions + negative_emotions + 0.001)
        subjectivity = intensity
        
        return {
            'emotions': final_emotions,
            'primary_emotion': primary_emotion,
            'intensity': intensity,
            'polarity': polarity,
            'subjectivity': subjectivity,
            'confidence_score': intensity
        }
    
    def _empty_analysis(self) -> Dict:
        """Return empty analysis for invalid input"""
        return {
            'emotions': {emotion: 0.0 for emotion in ['joy', 'sadness', 'anger', 'fear', 'surprise', 'disgust', 'trust', 'anticipation']},
            'primary_emotion': 'neutral',
            'intensity': 0.0,
            'polarity': 0.0,
            'subjectivity': 0.0,
            'confidence_score': 0.0
        }
    
    def get_emotion_insights(self, text: str) -> Dict:
        """Get detailed emotion insights and recommendations"""
        analysis = self.analyze_emotion(text)
        emotions = analysis['emotions']
        
        # Generate insights
        insights = {
            'dominant_emotions': [],
            'emotion_balance': 'neutral',
            'emotional_state': 'balanced',
            'recommendations': []
        }
        
        # Find dominant emotions (score > 0.3)
        dominant = [(emotion, score) for emotion, score in emotions.items() if score > 0.3]
        dominant.sort(key=lambda x: x[1], reverse=True)
        insights['dominant_emotions'] = dominant[:3]
        
        # Determine emotional balance
        positive_total = emotions['joy'] + emotions['trust'] + emotions['surprise'] + emotions['anticipation']
        negative_total = emotions['sadness'] + emotions['anger'] + emotions['fear'] + emotions['disgust']
        
        if positive_total > negative_total * 1.5:
            insights['emotion_balance'] = 'positive'
        elif negative_total > positive_total * 1.5:
            insights['emotion_balance'] = 'negative'
        else:
            insights['emotion_balance'] = 'neutral'
        
        # Provide recommendations based on emotions
        if emotions['sadness'] > 0.5:
            insights['recommendations'].append("Consider practicing gratitude or reaching out to supportive friends")
        if emotions['anger'] > 0.5:
            insights['recommendations'].append("Deep breathing or physical exercise might help manage these feelings")
        if emotions['fear'] > 0.5:
            insights['recommendations'].append("Breaking down concerns into manageable steps can help reduce anxiety")
        if emotions['joy'] > 0.5:
            insights['recommendations'].append("This seems like a positive memory worth cherishing and revisiting")
        
        return {**analysis, 'insights': insights}

# Global emotion analyzer instance
emotion_analyzer = EmotionAnalyzer()

# Utility functions
def quick_emotion_analysis(text: str) -> str:
    """Quick emotion analysis returning primary emotion"""
    analysis = emotion_analyzer.analyze_emotion(text)
    return analysis['primary_emotion']

def batch_emotion_analysis(texts: List[str]) -> List[Dict]:
    """Analyze emotions for multiple texts"""
    return [emotion_analyzer.analyze_emotion(text) for text in texts]
