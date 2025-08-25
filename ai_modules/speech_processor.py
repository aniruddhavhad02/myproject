import speech_recognition as sr
from pydub import AudioSegment
from pydub.silence import split_on_silence
import io
import os
import tempfile
from typing import Dict, List, Optional, Tuple, Union
import logging
from datetime import datetime
import wave
import audioop

class SpeechProcessor:
    """Advanced speech-to-text processor with multiple recognition engines"""
    
    def __init__(self):
        self.recognizer = sr.Recognizer()
        self.microphone = None
        self.supported_formats = ['.wav', '.mp3', '.m4a', '.flac', '.aiff', '.ogg']
        
        # Configure recognizer settings
        self.recognizer.energy_threshold = 300
        self.recognizer.dynamic_energy_threshold = True
        self.recognizer.dynamic_energy_adjustment_damping = 0.15
        self.recognizer.dynamic_energy_ratio = 1.5
        self.recognizer.pause_threshold = 0.8
        self.recognizer.operation_timeout = None
        self.recognizer.phrase_threshold = 0.3
        self.recognizer.non_speaking_duration = 0.5
        
        # Initialize microphone if available
        try:
            self.microphone = sr.Microphone()
            self._calibrate_microphone()
        except Exception as e:
            logging.warning(f"Microphone not available: {e}")
    
    def _calibrate_microphone(self):
        """Calibrate microphone for ambient noise"""
        if self.microphone:
            try:
                with self.microphone as source:
                    self.recognizer.adjust_for_ambient_noise(source, duration=1)
            except Exception as e:
                logging.warning(f"Could not calibrate microphone: {e}")
    
    def record_audio(self, duration: Optional[float] = None, timeout: float = 10.0) -> Optional[sr.AudioData]:
        """Record audio from microphone"""
        if not self.microphone:
            raise ValueError("No microphone available for recording")
        
        try:
            with self.microphone as source:
                print("Recording... Speak now!")
                if duration:
                    audio = self.recognizer.record(source, duration=duration, timeout=timeout)
                else:
                    audio = self.recognizer.listen(source, timeout=timeout, phrase_time_limit=duration)
                print("Recording complete!")
                return audio
        except sr.WaitTimeoutError:
            raise ValueError("Recording timeout - no speech detected")
        except Exception as e:
            raise ValueError(f"Recording failed: {str(e)}")
    
    def convert_audio_format(self, audio_file_path: str, target_format: str = "wav") -> str:
        """Convert audio file to target format"""
        if not os.path.exists(audio_file_path):
            raise FileNotFoundError(f"Audio file not found: {audio_file_path}")
        
        try:
            # Load audio file
            audio = AudioSegment.from_file(audio_file_path)
            
            # Convert to mono if stereo
            if audio.channels > 1:
                audio = audio.set_channels(1)
            
            # Set sample rate to 16kHz for better recognition
            audio = audio.set_frame_rate(16000)
            
            # Create temporary file for converted audio
            temp_file = tempfile.NamedTemporaryFile(suffix=f".{target_format}", delete=False)
            temp_path = temp_file.name
            temp_file.close()
            
            # Export in target format
            audio.export(temp_path, format=target_format)
            
            return temp_path
            
        except Exception as e:
            raise ValueError(f"Audio conversion failed: {str(e)}")
    
    def preprocess_audio(self, audio_file_path: str) -> str:
        """Preprocess audio file for better speech recognition"""
        try:
            # Load audio
            audio = AudioSegment.from_file(audio_file_path)
            
            # Normalize audio level
            audio = audio.normalize()
            
            # Remove silence at the beginning and end
            audio = self._trim_silence(audio)
            
            # Apply noise reduction if needed
            audio = self._reduce_noise(audio)
            
            # Convert to optimal format for recognition
            audio = audio.set_frame_rate(16000).set_channels(1)
            
            # Save preprocessed audio
            temp_file = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
            temp_path = temp_file.name
            temp_file.close()
            
            audio.export(temp_path, format="wav")
            
            return temp_path
            
        except Exception as e:
            raise ValueError(f"Audio preprocessing failed: {str(e)}")
    
    def _trim_silence(self, audio: AudioSegment, silence_thresh: int = -40) -> AudioSegment:
        """Remove silence from beginning and end of audio"""
        # Find non-silent chunks
        chunks = split_on_silence(
            audio,
            min_silence_len=500,  # 500ms minimum silence
            silence_thresh=silence_thresh,
            keep_silence=100  # Keep 100ms of silence
        )
        
        if chunks:
            return sum(chunks)
        return audio
    
    def _reduce_noise(self, audio: AudioSegment) -> AudioSegment:
        """Basic noise reduction (simple high-pass filter)"""
        try:
            # Apply simple high-pass filter to reduce low-frequency noise
            return audio.high_pass_filter(100)
        except:
            return audio
    
    def transcribe_audio_file(self, audio_file_path: str, language: str = "en-US") -> Dict:
        """Transcribe audio file to text using multiple engines"""
        if not os.path.exists(audio_file_path):
            raise FileNotFoundError(f"Audio file not found: {audio_file_path}")
        
        # Preprocess audio
        processed_audio_path = self.preprocess_audio(audio_file_path)
        
        try:
            # Load audio file
            with sr.AudioFile(processed_audio_path) as source:
                audio_data = self.recognizer.record(source)
            
            # Try multiple recognition engines
            transcription_results = {}
            
            # Google Speech Recognition (Free)
            try:
                google_text = self.recognizer.recognize_google(audio_data, language=language)
                transcription_results['google'] = {
                    'text': google_text,
                    'confidence': 0.8,  # Estimated confidence
                    'engine': 'google'
                }
            except sr.UnknownValueError:
                transcription_results['google'] = {'error': 'Could not understand audio'}
            except sr.RequestError as e:
                transcription_results['google'] = {'error': f'Google API error: {e}'}
            
            # Sphinx (Offline)
            try:
                sphinx_text = self.recognizer.recognize_sphinx(audio_data)
                transcription_results['sphinx'] = {
                    'text': sphinx_text,
                    'confidence': 0.6,  # Generally lower accuracy
                    'engine': 'sphinx'
                }
            except sr.UnknownValueError:
                transcription_results['sphinx'] = {'error': 'Could not understand audio'}
            except sr.RequestError as e:
                transcription_results['sphinx'] = {'error': f'Sphinx error: {e}'}
            
            # Choose best result
            best_result = self._select_best_transcription(transcription_results)
            
            # Get audio metadata
            audio_metadata = self._get_audio_metadata(audio_file_path)
            
            return {
                'transcription': best_result['text'] if 'text' in best_result else '',
                'confidence': best_result.get('confidence', 0.0),
                'engine_used': best_result.get('engine', 'none'),
                'all_results': transcription_results,
                'metadata': audio_metadata,
                'processed_at': datetime.utcnow().isoformat()
            }
            
        finally:
            # Clean up temporary file
            if os.path.exists(processed_audio_path):
                os.unlink(processed_audio_path)
    
    def transcribe_audio_data(self, audio_data: sr.AudioData, language: str = "en-US") -> Dict:
        """Transcribe audio data to text"""
        transcription_results = {}
        
        # Google Speech Recognition
        try:
            google_text = self.recognizer.recognize_google(audio_data, language=language)
            transcription_results['google'] = {
                'text': google_text,
                'confidence': 0.8,
                'engine': 'google'
            }
        except sr.UnknownValueError:
            transcription_results['google'] = {'error': 'Could not understand audio'}
        except sr.RequestError as e:
            transcription_results['google'] = {'error': f'Google API error: {e}'}
        
        # Sphinx (Offline)
        try:
            sphinx_text = self.recognizer.recognize_sphinx(audio_data)
            transcription_results['sphinx'] = {
                'text': sphinx_text,
                'confidence': 0.6,
                'engine': 'sphinx'
            }
        except sr.UnknownValueError:
            transcription_results['sphinx'] = {'error': 'Could not understand audio'}
        except sr.RequestError as e:
            transcription_results['sphinx'] = {'error': f'Sphinx error: {e}'}
        
        # Choose best result
        best_result = self._select_best_transcription(transcription_results)
        
        return {
            'transcription': best_result['text'] if 'text' in best_result else '',
            'confidence': best_result.get('confidence', 0.0),
            'engine_used': best_result.get('engine', 'none'),
            'all_results': transcription_results,
            'processed_at': datetime.utcnow().isoformat()
        }
    
    def _select_best_transcription(self, results: Dict) -> Dict:
        """Select the best transcription result from multiple engines"""
        valid_results = []
        
        for engine, result in results.items():
            if 'text' in result and result['text'].strip():
                valid_results.append(result)
        
        if not valid_results:
            return {'text': '', 'confidence': 0.0, 'engine': 'none'}
        
        # Choose result with highest confidence
        return max(valid_results, key=lambda x: x.get('confidence', 0.0))
    
    def _get_audio_metadata(self, audio_file_path: str) -> Dict:
        """Extract metadata from audio file"""
        try:
            audio = AudioSegment.from_file(audio_file_path)
            
            return {
                'duration_seconds': len(audio) / 1000.0,
                'sample_rate': audio.frame_rate,
                'channels': audio.channels,
                'frame_width': audio.frame_width,
                'frame_count': audio.frame_count(),
                'file_size_bytes': os.path.getsize(audio_file_path),
                'format': os.path.splitext(audio_file_path)[1].lower()
            }
        except Exception as e:
            return {'error': f'Could not extract metadata: {e}'}
    
    def split_long_audio(self, audio_file_path: str, chunk_length_ms: int = 60000) -> List[str]:
        """Split long audio file into chunks for better recognition"""
        try:
            audio = AudioSegment.from_file(audio_file_path)
            
            # If audio is short enough, return original
            if len(audio) <= chunk_length_ms:
                return [audio_file_path]
            
            chunk_paths = []
            
            # Split audio into chunks
            for i, chunk in enumerate(audio[::chunk_length_ms]):
                if len(chunk) < 1000:  # Skip chunks shorter than 1 second
                    continue
                
                temp_file = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
                temp_path = temp_file.name
                temp_file.close()
                
                chunk.export(temp_path, format="wav")
                chunk_paths.append(temp_path)
            
            return chunk_paths
            
        except Exception as e:
            raise ValueError(f"Audio splitting failed: {str(e)}")
    
    def transcribe_long_audio(self, audio_file_path: str, language: str = "en-US") -> Dict:
        """Transcribe long audio file by splitting into chunks"""
        try:
            # Split audio into manageable chunks
            chunk_paths = self.split_long_audio(audio_file_path)
            
            all_transcriptions = []
            combined_confidence = []
            
            for i, chunk_path in enumerate(chunk_paths):
                print(f"Processing chunk {i+1}/{len(chunk_paths)}...")
                
                try:
                    result = self.transcribe_audio_file(chunk_path, language)
                    
                    if result['transcription'].strip():
                        all_transcriptions.append(result['transcription'])
                        combined_confidence.append(result['confidence'])
                    
                except Exception as e:
                    logging.warning(f"Failed to transcribe chunk {i+1}: {e}")
                
                # Clean up chunk file
                if chunk_path != audio_file_path:  # Don't delete original file
                    try:
                        os.unlink(chunk_path)
                    except:
                        pass
            
            # Combine results
            combined_text = ' '.join(all_transcriptions)
            avg_confidence = sum(combined_confidence) / len(combined_confidence) if combined_confidence else 0.0
            
            return {
                'transcription': combined_text,
                'confidence': avg_confidence,
                'chunk_count': len(chunk_paths),
                'successful_chunks': len(all_transcriptions),
                'processed_at': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            raise ValueError(f"Long audio transcription failed: {str(e)}")
    
    def record_and_transcribe(self, duration: Optional[float] = None, language: str = "en-US") -> Dict:
        """Record audio and immediately transcribe it"""
        try:
            # Record audio
            audio_data = self.record_audio(duration)
            
            # Transcribe
            result = self.transcribe_audio_data(audio_data, language)
            
            return result
            
        except Exception as e:
            raise ValueError(f"Record and transcribe failed: {str(e)}")

# Global speech processor instance
speech_processor = SpeechProcessor()

# Utility functions
def transcribe_file(file_path: str, language: str = "en-US") -> str:
    """Quick file transcription returning just the text"""
    result = speech_processor.transcribe_audio_file(file_path, language)
    return result['transcription']

def is_audio_file(file_path: str) -> bool:
    """Check if file is a supported audio format"""
    ext = os.path.splitext(file_path)[1].lower()
    return ext in speech_processor.supported_formats

def get_supported_formats() -> List[str]:
    """Get list of supported audio formats"""
    return speech_processor.supported_formats.copy()

class VoiceMemoryProcessor:
    """Specialized processor for voice memories"""
    
    def __init__(self, speech_processor: SpeechProcessor):
        self.speech_processor = speech_processor
    
    def process_voice_memory(self, audio_file_path: str, title: str = "", language: str = "en-US") -> Dict:
        """Process a voice recording into a memory"""
        try:
            # Transcribe audio
            transcription_result = self.speech_processor.transcribe_audio_file(audio_file_path, language)
            
            # Extract key information
            text_content = transcription_result['transcription']
            
            # Generate title if not provided
            if not title and text_content:
                title = self._generate_title_from_text(text_content)
            
            # Extract keywords
            keywords = self._extract_keywords(text_content)
            
            return {
                'title': title,
                'content': text_content,
                'content_type': 'voice',
                'original_audio_path': audio_file_path,
                'transcription_confidence': transcription_result['confidence'],
                'keywords': keywords,
                'audio_metadata': transcription_result.get('metadata', {}),
                'processing_metadata': {
                    'processed_at': datetime.utcnow().isoformat(),
                    'engine_used': transcription_result['engine_used'],
                    'language': language
                }
            }
            
        except Exception as e:
            raise ValueError(f"Voice memory processing failed: {str(e)}")
    
    def _generate_title_from_text(self, text: str, max_words: int = 6) -> str:
        """Generate a title from transcribed text"""
        if not text:
            return "Voice Memory"
        
        # Take first few words as title
        words = text.split()[:max_words]
        title = ' '.join(words)
        
        # Add ellipsis if text was truncated
        if len(text.split()) > max_words:
            title += "..."
        
        return title or "Voice Memory"
    
    def _extract_keywords(self, text: str, max_keywords: int = 10) -> List[str]:
        """Extract keywords from transcribed text"""
        if not text:
            return []
        
        # Simple keyword extraction (can be enhanced with NLP libraries)
        words = text.lower().split()
        
        # Remove common stop words
        stop_words = {
            'i', 'me', 'my', 'myself', 'we', 'our', 'ours', 'ourselves', 'you', 'your', 'yours',
            'yourself', 'yourselves', 'he', 'him', 'his', 'himself', 'she', 'her', 'hers',
            'herself', 'it', 'its', 'itself', 'they', 'them', 'their', 'theirs', 'themselves',
            'what', 'which', 'who', 'whom', 'this', 'that', 'these', 'those', 'am', 'is', 'are',
            'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had', 'having', 'do', 'does',
            'did', 'doing', 'a', 'an', 'the', 'and', 'but', 'if', 'or', 'because', 'as', 'until',
            'while', 'of', 'at', 'by', 'for', 'with', 'through', 'during', 'before', 'after',
            'above', 'below', 'up', 'down', 'in', 'out', 'on', 'off', 'over', 'under', 'again',
            'further', 'then', 'once'
        }
        
        # Filter words
        keywords = []
        for word in words:
            # Clean word
            clean_word = ''.join(char for char in word if char.isalnum())
            
            if (len(clean_word) > 2 and 
                clean_word not in stop_words and 
                clean_word not in keywords):
                keywords.append(clean_word)
        
        return keywords[:max_keywords]

# Global voice memory processor
voice_memory_processor = VoiceMemoryProcessor(speech_processor)
