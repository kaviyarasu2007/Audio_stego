import numpy as np
import wave
import io
import hashlib
import base64
from cryptography.fernet import Fernet
import os
from pathlib import Path
import subprocess
import tempfile

class AudioSteganography:
    """Audio steganography engine using LSB method"""
    
    def __init__(self, password=None):
        self.password = password
    
    def encode(self, input_file, message, output_file, password=None):
        """Encode message into audio file"""
        try:
            print(f"🎵 Processing: {input_file}")
            
            # Convert to WAV if not already
            if not input_file.lower().endswith('.wav'):
                print(f"🔄 Converting {Path(input_file).suffix} to WAV...")
                wav_file = self._convert_to_wav(input_file)
                if not wav_file:
                    print("❌ Failed to convert to WAV")
                    return False
                input_file = wav_file
                print(f"✅ Converted to: {input_file}")
            
            # Read WAV file
            with wave.open(input_file, 'rb') as wav:
                params = wav.getparams()
                frames = wav.readframes(wav.getnframes())
            
            print(f"📊 Audio info: {params.nchannels}ch, {params.framerate}Hz, {params.sampwidth}byte")
            print(f"📊 Total samples: {len(frames) // params.sampwidth}")
            
            # Encrypt message if password provided
            if password:
                print(f"🔑 Encrypting message...")
                message = self._encrypt_text(message, password)
            
            # Convert message to binary
            binary_msg = self._text_to_binary(message)
            print(f"🔢 Message binary: {len(binary_msg)} bits")
            
            # Add header: 32 bits for message length
            header = format(len(binary_msg), '032b')
            full_data = header + binary_msg
            print(f"📦 Total data to encode: {len(full_data)} bits")
            
            # Convert to numpy array with WRITABLE buffer
            if params.sampwidth == 1:
                dtype = np.uint8
            elif params.sampwidth == 2:
                dtype = np.int16
            else:
                print(f"❌ Unsupported sample width: {params.sampwidth}")
                return False
            
            # Create writable numpy array
            samples = np.frombuffer(frames, dtype=dtype).copy()  # Use copy() to make it writable
            
            # Check capacity
            if len(full_data) > len(samples):
                print(f"❌ Message too large!")
                print(f"   Need: {len(full_data)} samples")
                print(f"   Have: {len(samples)} samples")
                print(f"   Max chars: {(len(samples) - 32) // 8}")
                return False
            
            print(f"✅ Capacity check passed")
            print(f"   Encoding {len(full_data)} bits into {len(samples)} samples")
            
            # Encode using LSB - SIMPLIFIED VERSION
            print("🔧 Encoding data...")
            for i in range(len(full_data)):
                bit = int(full_data[i])
                # Clear LSB and set new bit
                samples[i] = (samples[i] & ~1) | bit
            
            print("✅ Encoding complete")
            
            # Write to output file
            encoded_frames = samples.tobytes()
            
            # Determine output format
            if output_file.lower().endswith('.wav'):
                # Save as WAV
                with wave.open(output_file, 'wb') as out_wav:
                    out_wav.setparams(params)
                    out_wav.writeframes(encoded_frames)
                print(f"💾 Saved as WAV: {output_file}")
            else:
                # Save as WAV first, then convert to requested format
                temp_wav = "temp_encoded.wav"
                with wave.open(temp_wav, 'wb') as out_wav:
                    out_wav.setparams(params)
                    out_wav.writeframes(encoded_frames)
                
                # Convert to target format
                self._convert_audio(temp_wav, output_file)
                os.remove(temp_wav)
                print(f"💾 Saved as {Path(output_file).suffix}: {output_file}")
            
            # Cleanup temp file if we created one
            if 'temp_convert.wav' in input_file and os.path.exists(input_file):
                os.remove(input_file)
            
            return True
            
        except Exception as e:
            print(f"❌ Encode error: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def decode(self, input_file, password=None):
        """Decode message from audio file"""
        try:
            print(f"🎵 Processing: {input_file}")
            
            # Convert to WAV if not already
            if not input_file.lower().endswith('.wav'):
                print(f"🔄 Converting to WAV...")
                wav_file = self._convert_to_wav(input_file)
                if not wav_file:
                    print("❌ Failed to convert to WAV")
                    return None
                input_file = wav_file
            
            # Read WAV file
            with wave.open(input_file, 'rb') as wav:
                frames = wav.readframes(wav.getnframes())
                params = wav.getparams()
            
            print(f"📊 Audio info: {params.nchannels}ch, {params.framerate}Hz")
            
            # Convert to numpy array
            if params.sampwidth == 1:
                dtype = np.uint8
            elif params.sampwidth == 2:
                dtype = np.int16
            else:
                return None
            
            samples = np.frombuffer(frames, dtype=dtype)
            print(f"📊 Samples to analyze: {len(samples)}")
            
            # Extract LSBs (more samples for better chance)
            max_samples = min(len(samples), 200000)
            print(f"🔍 Extracting LSBs from {max_samples} samples...")
            binary_data = ''.join(str(sample & 1) for sample in samples[:max_samples])
            
            # Parse header (first 32 bits)
            header_size = 32
            if len(binary_data) < header_size:
                print("❌ No header found")
                return None
            
            msg_length = int(binary_data[:header_size], 2)
            print(f"📊 Message length from header: {msg_length} bits")
            
            # Extract message
            message_start = header_size
            message_end = message_start + msg_length
            
            if message_end > len(binary_data):
                print(f"⚠️ Not enough samples. Need {message_end}, have {len(binary_data)}")
                # Try with what we have
                msg_binary = binary_data[message_start:]
            else:
                msg_binary = binary_data[message_start:message_end]
            
            message = self._binary_to_text(msg_binary)
            
            # Decrypt if password provided
            if password and message:
                try:
                    message = self._decrypt_text(message, password)
                except:
                    message = "[Decryption failed - wrong password?]"
            
            print(f"✅ Decoding complete")
            return message
            
        except Exception as e:
            print(f"❌ Decode error: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def _convert_to_wav(self, input_file):
        """Convert any audio file to WAV using ffmpeg"""
        try:
            # Create temp WAV file
            temp_wav = tempfile.NamedTemporaryFile(suffix='.wav', delete=False).name
            
            # Use ffmpeg to convert
            cmd = ['ffmpeg', '-i', input_file, '-ac', '1', '-ar', '44100', temp_wav, '-y']
            
            print(f"🔄 Running: {' '.join(cmd)}")
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode != 0:
                print(f"❌ FFmpeg error: {result.stderr}")
                return None
            
            if os.path.exists(temp_wav) and os.path.getsize(temp_wav) > 0:
                print(f"✅ Converted to WAV: {temp_wav}")
                return temp_wav
            else:
                print("❌ Conversion failed - empty output")
                return None
                
        except Exception as e:
            print(f"❌ Conversion error: {e}")
            return None
    
    def _convert_audio(self, input_file, output_file):
        """Convert audio file to different format"""
        try:
            cmd = ['ffmpeg', '-i', input_file, output_file, '-y']
            subprocess.run(cmd, capture_output=True)
            return True
        except:
            return False
    
    def create_audio_with_message(self, message, output_file, duration=3.0, 
                                 audio_type='sine', password=None):
        """Create new audio file with hidden message"""
        try:
            print(f"🎵 Creating {duration}s {audio_type} audio...")
            
            # Encrypt if password provided
            if password:
                message = self._encrypt_text(message, password)
            
            # Create audio signal
            sample_rate = 44100
            samples = int(sample_rate * duration)
            t = np.linspace(0, duration, samples, False)
            
            if audio_type == 'sine':
                # Sine wave at 440Hz (A4)
                audio = 0.5 * np.sin(2 * np.pi * 440 * t)
                print("🎵 Generated sine wave (440Hz)")
            elif audio_type == 'white':
                # White noise
                audio = np.random.uniform(-0.5, 0.5, samples)
                print("🎵 Generated white noise")
            else:
                audio = 0.5 * np.sin(2 * np.pi * 440 * t)
            
            # Normalize
            audio = audio / np.max(np.abs(audio))
            
            # Convert to 16-bit PCM
            audio = (audio * 32767).astype(np.int16)
            
            # Convert message to binary
            binary_msg = self._text_to_binary(message)
            header = format(len(binary_msg), '032b')
            full_data = header + binary_msg
            
            print(f"📝 Message: {len(binary_msg)} bits")
            print(f"📦 Total data: {len(full_data)} bits")
            
            # Check capacity
            if len(full_data) > len(audio):
                print(f"❌ Message too long!")
                return False
            
            # Encode in LSB
            print("🔧 Encoding message...")
            for i in range(len(full_data)):
                bit = int(full_data[i])
                audio[i] = (audio[i] & ~1) | bit
            
            # Save as WAV
            with wave.open(output_file, 'wb') as wav:
                wav.setnchannels(1)  # Mono
                wav.setsampwidth(2)  # 16-bit
                wav.setframerate(sample_rate)
                wav.writeframes(audio.tobytes())
            
            print(f"✅ Created: {output_file}")
            return True
            
        except Exception as e:
            print(f"❌ Create error: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def get_capacity(self, input_file):
        """Calculate maximum message capacity"""
        try:
            # Convert to WAV first for accurate calculation
            wav_file = self._convert_to_wav(input_file)
            if not wav_file:
                return {'max_chars': 0, 'safe_chars': 0, 'total_bits': 0}
            
            with wave.open(wav_file, 'rb') as wav:
                frames = wav.readframes(wav.getnframes())
                params = wav.getparams()
            
            total_samples = len(frames) // params.sampwidth
            
            # Each char = 8 bits + 32 bits header
            max_chars = (total_samples - 32) // 8
            safe_chars = max(0, max_chars // 2)  # Safe capacity
            
            # Cleanup
            if wav_file != input_file and os.path.exists(wav_file):
                os.remove(wav_file)
            
            return {
                'max_chars': max_chars,
                'safe_chars': safe_chars,
                'total_bits': total_samples
            }
            
        except:
            return {'max_chars': 0, 'safe_chars': 0, 'total_bits': 0}
    
    def get_audio_info(self, input_file):
        """Get audio file information"""
        try:
            size_mb = os.path.getsize(input_file) / 1024 / 1024
            
            # Try to get info from WAV
            wav_file = self._convert_to_wav(input_file)
            if wav_file:
                with wave.open(wav_file, 'rb') as wav:
                    params = wav.getparams()
                    frames = wav.getnframes()
                
                duration = frames / params.framerate
                
                # Cleanup
                if wav_file != input_file:
                    os.remove(wav_file)
                
                return {
                    'size_mb': size_mb,
                    'format': Path(input_file).suffix.upper()[1:],
                    'duration': duration,
                    'channels': params.nchannels,
                    'sample_rate': params.framerate,
                    'sample_width': params.sampwidth * 8,
                    'frames': frames
                }
            else:
                return {
                    'size_mb': size_mb,
                    'format': Path(input_file).suffix.upper()[1:],
                    'duration': 0,
                    'channels': 0,
                    'sample_rate': 0,
                    'sample_width': 0,
                    'frames': 0
                }
                
        except Exception as e:
            return {
                'size_mb': size_mb if 'size_mb' in locals() else 0,
                'format': 'Unknown',
                'duration': 0,
                'channels': 0,
                'sample_rate': 0,
                'sample_width': 0,
                'frames': 0,
                'error': str(e)
            }
    
    # Helper methods
    def _text_to_binary(self, text):
        """Convert text to binary string"""
        return ''.join(format(ord(c), '08b') for c in text)
    
    def _binary_to_text(self, binary):
        """Convert binary string to text"""
        chars = []
        for i in range(0, len(binary), 8):
            byte = binary[i:i+8]
            if len(byte) == 8:
                try:
                    chars.append(chr(int(byte, 2)))
                except:
                    pass
        return ''.join(chars)
    
    def _encrypt_text(self, text, password):
        """Encrypt text with password"""
        key = hashlib.sha256(password.encode()).digest()
        fernet_key = base64.urlsafe_b64encode(key[:32])
        cipher = Fernet(fernet_key)
        return cipher.encrypt(text.encode()).decode('latin-1')
    
    def _decrypt_text(self, text, password):
        """Decrypt text with password"""
        key = hashlib.sha256(password.encode()).digest()
        fernet_key = base64.urlsafe_b64encode(key[:32])
        cipher = Fernet(fernet_key)
        return cipher.decrypt(text.encode('latin-1')).decode()
