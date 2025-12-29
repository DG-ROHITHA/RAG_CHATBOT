import speech_recognition as sr
import pyttsx3
from gtts import gTTS
import tempfile
import os
from pydub import AudioSegment
from pydub.playback import play
import io

class VoiceAssistant:
    def __init__(self):
        self.recognizer = sr.Recognizer()
        self.engine = pyttsx3.init()
        
        # Configure voice engine
        voices = self.engine.getProperty('voices')
        self.engine.setProperty('voice', voices[0].id)  # Female voice
        self.engine.setProperty('rate', 150)  # Speech speed
        
    def speech_to_text(self, audio_file=None, use_microphone=True):
        """Convert speech to text"""
        try:
            if use_microphone:
                with sr.Microphone() as source:
                    print("Listening...")
                    self.recognizer.adjust_for_ambient_noise(source)
                    audio = self.recognizer.listen(source, timeout=5, phrase_time_limit=10)
            else:
                # Load audio file
                with sr.AudioFile(audio_file) as source:
                    audio = self.recognizer.record(source)
            
            # Recognize speech
            text = self.recognizer.recognize_google(audio)
            return {"text": text, "success": True}
            
        except sr.UnknownValueError:
            return {"text": "Could not understand audio", "success": False}
        except sr.RequestError as e:
            return {"text": f"Speech recognition error: {e}", "success": False}
        except Exception as e:
            return {"text": f"Error: {str(e)}", "success": False}
    
    def text_to_speech(self, text: str, output_file=None, use_gtts=True):
        """Convert text to speech"""
        try:
            if use_gtts:
                # Use Google TTS (better quality)
                tts = gTTS(text=text, lang='en', slow=False)
                
                if output_file:
                    tts.save(output_file)
                    return {"file": output_file, "success": True}
                else:
                    # Play directly
                    with tempfile.NamedTemporaryFile(delete=False, suffix='.mp3') as f:
                        tts.save(f.name)
                        audio = AudioSegment.from_mp3(f.name)
                        play(audio)
                        os.unlink(f.name)
                    return {"success": True}
            else:
                # Use pyttsx3 (offline)
                self.engine.say(text)
                self.engine.runAndWait()
                return {"success": True}
                
        except Exception as e:
            return {"error": str(e), "success": False}
    
    def process_voice_command(self, command: str, rag_engine):
        """Process voice command through RAG"""
        # Add voice context
        voice_prompt = f"User said via voice: {command}"
        response = rag_engine.chat_response(voice_prompt)
        
        # Convert response to speech
        if response.get('analysis'):
            speech_text = response['analysis']
        elif response.get('information'):
            speech_text = response['information']
        else:
            speech_text = response.get('response', 'I did not understand that.')
        
        return {
            "text_response": speech_text,
            "voice_file": self.text_to_speech(speech_text[:500]),  # Limit for speech
            "command": command
        }