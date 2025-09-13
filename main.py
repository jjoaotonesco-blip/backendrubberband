from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import pyrubberband as pyrb
import soundfile as sf
import numpy as np
import base64
import io
import json
from typing import Optional
from pedalboard import Reverb, Delay, LowpassFilter, Compressor, Pedalboard

app = FastAPI(title="Sadify Audio Processor")

# Enable CORS for frontend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def apply_audio_effects(audio_data: np.ndarray, sample_rate: int, params: dict) -> tuple[np.ndarray, str]:
    """Apply audio effects based on parameters and return processed audio with description."""
    effects_applied = []
    processed_audio = audio_data.copy()
    
    # Apply tempo changes using pyrubberband
    if "tempo" in params and params["tempo"] != 1.0:
        tempo = max(0.5, min(2.0, params["tempo"]))
        processed_audio = pyrb.time_stretch(processed_audio, sample_rate, tempo)
        effects_applied.append(f"Tempo: {tempo}x")
    
    # Apply pitch changes using pyrubberband
    if "pitch" in params and params["pitch"] != 0:
        pitch = max(-12, min(12, int(params["pitch"])))
        processed_audio = pyrb.pitch_shift(processed_audio, sample_rate, pitch, preserve_formants=True)
        effects_applied.append(f"Pitch: {pitch:+d} semitones")
    
    # Apply additional effects using Pedalboard
    board = Pedalboard()
    
    if "reverb_wet" in params and params["reverb_wet"] > 0:
        reverb_wet = max(0, min(1, params["reverb_wet"]))
        board.append(Reverb(wet_level=reverb_wet))
        effects_applied.append(f"Reverb: {reverb_wet:.1f}")
    
    if "delay_seconds" in params and params["delay_seconds"] > 0:
        delay_seconds = max(0, min(1.5, params["delay_seconds"]))
        delay_feedback = max(0, min(0.95, params.get("delay_feedback", 0.3)))
        board.append(Delay(delay_seconds=delay_seconds, feedback=delay_feedback))
        effects_applied.append(f"Delay: {delay_seconds:.1f}s (feedback: {delay_feedback:.1f})")
    
    if "lowpass" in params and params["lowpass"] < 20000:
        lowpass_freq = max(200, min(20000, params["lowpass"]))
        board.append(LowpassFilter(cutoff_frequency_hz=lowpass_freq))
        effects_applied.append(f"Lowpass: {lowpass_freq}Hz")
    
    # Apply pedalboard effects if any were added
    if len(board) > 0:
        processed_audio = board(processed_audio, sample_rate)
    
    description = "Effects applied: " + ", ".join(effects_applied) if effects_applied else "No effects applied"
    return processed_audio, description

@app.post("/sadify")
async def sadify_audio(
    file: UploadFile = File(...),
    params_json: str = Form(...)
):
    """Process audio file with specified effects."""
    try:
        # Parse parameters
        params = json.loads(params_json)
        
        # Read uploaded audio file
        audio_bytes = await file.read()
        
        # Load audio using soundfile
        audio_data, sample_rate = sf.read(io.BytesIO(audio_bytes))
        
        # Ensure audio is in the right format (mono or stereo)
        if len(audio_data.shape) == 1:
            # Mono audio
            audio_data = audio_data.reshape(-1, 1)
        
        # Apply effects
        processed_audio, description = apply_audio_effects(audio_data, sample_rate, params)
        
        # Convert processed audio back to bytes
        output_buffer = io.BytesIO()
        sf.write(output_buffer, processed_audio, sample_rate, format='WAV')
        output_buffer.seek(0)
        
        # Encode to base64
        audio_base64 = base64.b64encode(output_buffer.read()).decode('utf-8')
        
        return {
            "audio_base64_wav": audio_base64,
            "description": description,
            "sample_rate": sample_rate
        }
        
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON in params_json")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing audio: {str(e)}")

@app.get("/")
async def root():
    return {"message": "Sadify Audio Processor API"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
