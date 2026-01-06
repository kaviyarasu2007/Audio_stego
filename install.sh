#!/bin/bash

echo "Installing Audio Steganography CLI Tool..."

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install numpy soundfile cryptography

# Make script executable
chmod +x audio_stego.py

# Create symbolic link
ln -sf $(pwd)/audio_stego.py /usr/local/bin/audio-stego 2>/dev/null || true

echo ""
echo "✅ Installation complete!"
echo ""
echo "Usage:"
echo "  audio-stego encode -i input.wav -m 'secret' -o output.wav"
echo "  audio-stego decode -i secret.wav"
echo ""
echo "Or: python audio_stego.py [command]"
