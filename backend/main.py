from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image
import pytesseract
import speech_recognition as sr
import io
import os

app = FastAPI()

# Allow frontend to access backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Change to your frontend URL in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {"message": "Cherish Cloud backend is running!"}

@app.post("/upload-voice/")
async def upload_voice(file: UploadFile = File(...)):
    contents = await file.read()
    filename = f"voice_{file.filename}"
    with open(filename, "wb") as f:
        f.write(contents)
    return {"filename": filename, "message": "Voice file saved."}

@app.post("/image-to-text/")
async def image_to_text(file: UploadFile = File(...)):
    contents = await file.read()
    image = Image.open(io.BytesIO(contents))
    text = pytesseract.image_to_string(image)
    return {"text": text}

@app.post("/voice-to-text/")
async def voice_to_text(file: UploadFile = File(...)):
    contents = await file.read()
    filename = "temp_voice.wav"
    with open(filename, "wb") as f:
        f.write(contents)
    recognizer = sr.Recognizer()
    with sr.AudioFile(filename) as source:
        audio = recognizer.record(source)
    try:
        text = recognizer.recognize_google(audio)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    os.remove(filename)
    return {"text": text}