#!/usr/bin/env python3
"""
Audio Steganography CLI Tool
Hide and extract secret messages in audio files
"""

import argparse
import sys
import os
from pathlib import Path
from stego_engine import AudioSteganography
import numpy as np
import wave
import soundfile as sf

def print_banner():
    """Print tool banner"""
    banner = """
    ╔══════════════════════════════════════════════════════╗
    ║      🎵 AUDIO STEGANOGRAPHY CLI TOOL v1.0            ║
    ║      Hide and extract secret messages in audio       ║
    ╚══════════════════════════════════════════════════════╝
    """
    print(banner)

def encode_command(args):
    """Encode message into audio file"""
    print(f"🔐 Encoding message into: {args.input}")
    
    # Check if input file exists
    if not os.path.exists(args.input):
        print(f"❌ Error: Input file '{args.input}' not found!")
        return False
    
    # Get message
    message = args.message
    if args.message_file:
        try:
            with open(args.message_file, 'r') as f:
                message = f.read()
        except Exception as e:
            print(f"❌ Error reading message file: {e}")
            return False
    
    if not message:
        print("❌ Error: No message provided!")
        return False
    
    # Check capacity
    stego = AudioSteganography(args.password)
    capacity_info = stego.get_capacity(args.input)
    
    if capacity_info['max_chars'] < len(message):
        print(f"❌ Error: Message too long!")
        print(f"   Message: {len(message)} characters")
        print(f"   Capacity: {capacity_info['max_chars']} characters")
        print(f"   Try: Shorter message or larger audio file")
        return False
    
    print(f"📊 File capacity: {capacity_info['max_chars']} characters")
    print(f"📝 Message length: {len(message)} characters")
    print(f"🔑 Password: {'Yes' if args.password else 'No'}")
    
    # Encode
    try:
        output_file = args.output or f"secret_{Path(args.input).name}"
        
        print("🔄 Encoding message...")
        success = stego.encode(args.input, message, output_file, args.password)
        
        if success:
            print(f"✅ Success! Encoded file saved as: {output_file}")
            
            # Show file info
            if os.path.exists(output_file):
                size = os.path.getsize(output_file) / 1024 / 1024
                print(f"📁 Output size: {size:.2f} MB")
            
            return True
        else:
            print("❌ Encoding failed!")
            return False
            
    except Exception as e:
        print(f"❌ Error during encoding: {e}")
        return False

def decode_command(args):
    """Decode message from audio file"""
    print(f"🔍 Decoding message from: {args.input}")
    
    if not os.path.exists(args.input):
        print(f"❌ Error: Input file '{args.input}' not found!")
        return False
    
    try:
        stego = AudioSteganography(args.password)
        
        print("🔄 Decoding message...")
        message = stego.decode(args.input, args.password)
        
        if message:
            print("✅ Message found!")
            print("\n" + "="*50)
            print("📨 DECODED MESSAGE:")
            print("="*50)
            print(message)
            print("="*50)
            
            # Save to file if requested
            if args.output:
                with open(args.output, 'w') as f:
                    f.write(message)
                print(f"\n💾 Message saved to: {args.output}")
            
            return True
        else:
            print("❌ No hidden message found or wrong password!")
            return False
            
    except Exception as e:
        print(f"❌ Error during decoding: {e}")
        return False

def analyze_command(args):
    """Analyze audio file for steganography"""
    print(f"🔬 Analyzing: {args.input}")
    
    if not os.path.exists(args.input):
        print(f"❌ Error: Input file '{args.input}' not found!")
        return False
    
    try:
        stego = AudioSteganography()
        
        # Get file info
        info = stego.get_audio_info(args.input)
        
        print("\n📊 AUDIO FILE ANALYSIS:")
        print("="*50)
        print(f"📁 File: {args.input}")
        print(f"📊 Size: {info['size_mb']:.2f} MB")
        print(f"🎵 Format: {info['format']}")
        print(f"⏱️ Duration: {info['duration']:.2f} seconds")
        print(f"🔊 Channels: {info['channels']}")
        print(f"📈 Sample Rate: {info['sample_rate']} Hz")
        print(f"🔢 Sample Width: {info['sample_width']} bits")
        print("="*50)
        
        # Calculate capacity
        capacity = stego.get_capacity(args.input)
        print(f"\n🧮 STEGANOGRAPHY CAPACITY:")
        print("="*50)
        print(f"📝 Maximum characters: {capacity['max_chars']}")
        print(f"🔐 With encryption overhead: {capacity['safe_chars']}")
        print(f"🔢 Total bits available: {capacity['total_bits']:,}")
        print(f"⚡ Bits per second: {capacity['bps']:,}")
        print("="*50)
        
        # Detect steganography
        print(f"\n🔍 STEGANOGRAPHY DETECTION:")
        print("="*50)
        detection = stego.detect_steganography(args.input)
        
        if detection['suspicious']:
            print("⚠️  SUSPICIOUS: This file might contain hidden data!")
            print(f"   LSB randomness: {detection['lsb_randomness']:.2%}")
            print(f"   Metadata anomalies: {detection['metadata_anomalies']}")
        else:
            print("✅ CLEAN: No obvious steganography detected")
            print(f"   LSB randomness: {detection['lsb_randomness']:.2%}")
        
        print("="*50)
        
        return True
        
    except Exception as e:
        print(f"❌ Error during analysis: {e}")
        return False

def create_command(args):
    """Create a new audio file with hidden message"""
    print(f"🎵 Creating new audio file...")
    
    try:
        stego = AudioSteganography(args.password)
        
        message = args.message
        if args.message_file:
            with open(args.message_file, 'r') as f:
                message = f.read()
        
        if not message:
            print("❌ Error: No message provided!")
            return False
        
        print(f"📝 Message length: {len(message)} characters")
        print(f"🔑 Password: {'Yes' if args.password else 'No'}")
        print(f"🎵 Audio type: {args.type}")
        print(f"⏱️ Duration: {args.duration} seconds")
        
        output_file = args.output or "hidden_audio.wav"
        
        print("🔄 Creating audio file with hidden message...")
        success = stego.create_audio_with_message(
            message, 
            output_file,
            duration=args.duration,
            audio_type=args.type,
            password=args.password
        )
        
        if success:
            print(f"✅ Success! File created: {output_file}")
            
            if os.path.exists(output_file):
                size = os.path.getsize(output_file) / 1024 / 1024
                print(f"📁 File size: {size:.2f} MB")
            
            return True
        else:
            print("❌ Failed to create audio file!")
            return False
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def benchmark_command(args):
    """Benchmark steganography performance"""
    print("⚡ Running steganography benchmark...")
    
    try:
        stego = AudioSteganography()
        
        # Create test files
        test_sizes = [1, 5, 10]  # MB
        results = []
        
        for size_mb in test_sizes:
            print(f"\n📊 Testing with {size_mb}MB file...")
            
            # Create test audio
            test_file = f"benchmark_{size_mb}mb.wav"
            test_message = "X" * 1000  # 1000 character test message
            
            import time
            start = time.time()
            
            # Encode
            stego.create_audio_with_message(
                test_message,
                test_file,
                duration=size_mb * 2,  # Rough size estimation
                audio_type='sine'
            )
            
            encode_time = time.time() - start
            
            # Decode
            start = time.time()
            decoded = stego.decode(test_file)
            decode_time = time.time() - start
            
            # Cleanup
            if os.path.exists(test_file):
                os.remove(test_file)
            
            results.append({
                'size_mb': size_mb,
                'encode_time': encode_time,
                'decode_time': decode_time,
                'success': decoded is not None
            })
            
            print(f"   Encode: {encode_time:.2f}s")
            print(f"   Decode: {decode_time:.2f}s")
            print(f"   Success: {decoded is not None}")
        
        # Print summary
        print("\n" + "="*50)
        print("📈 BENCHMARK RESULTS:")
        print("="*50)
        for r in results:
            print(f"  {r['size_mb']}MB: Encode={r['encode_time']:.2f}s, "
                  f"Decode={r['decode_time']:.2f}s")
        print("="*50)
        
        return True
        
    except Exception as e:
        print(f"❌ Benchmark failed: {e}")
        return False

def main():
    """Main CLI entry point"""
    parser = argparse.ArgumentParser(
        description="Audio Steganography CLI Tool - Hide messages in audio files",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s encode -i music.wav -m "My secret" -o secret.wav
  %(prog)s decode -i secret.wav -p mypassword
  %(prog)s analyze -i audio.mp3
  %(prog)s create -m "Hidden message" --type sine --duration 5
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Command to execute')
    
    # Encode command
    encode_parser = subparsers.add_parser('encode', help='Hide message in audio file')
    encode_parser.add_argument('-i', '--input', required=True, help='Input audio file')
    encode_parser.add_argument('-m', '--message', help='Secret message to hide')
    encode_parser.add_argument('-f', '--message-file', help='File containing secret message')
    encode_parser.add_argument('-o', '--output', help='Output file (default: secret_input.wav)')
    encode_parser.add_argument('-p', '--password', help='Password for encryption')
    
    # Decode command
    decode_parser = subparsers.add_parser('decode', help='Extract message from audio file')
    decode_parser.add_argument('-i', '--input', required=True, help='Input audio file')
    decode_parser.add_argument('-o', '--output', help='Save message to file')
    decode_parser.add_argument('-p', '--password', help='Password for decryption')
    
    # Analyze command
    analyze_parser = subparsers.add_parser('analyze', help='Analyze audio file')
    analyze_parser.add_argument('-i', '--input', required=True, help='Input audio file')
    
    # Create command
    create_parser = subparsers.add_parser('create', help='Create new audio with hidden message')
    create_parser.add_argument('-m', '--message', help='Secret message to hide')
    create_parser.add_argument('-f', '--message-file', help='File containing secret message')
    create_parser.add_argument('-o', '--output', help='Output file (default: hidden_audio.wav)')
    create_parser.add_argument('-p', '--password', help='Password for encryption')
    create_parser.add_argument('--type', choices=['sine', 'white', 'pink'], default='sine',
                              help='Type of audio to generate')
    create_parser.add_argument('--duration', type=float, default=3.0,
                              help='Duration in seconds')
    
    # Benchmark command
    benchmark_parser = subparsers.add_parser('benchmark', help='Run performance benchmark')
    
    args = parser.parse_args()
    
    if not args.command:
        print_banner()
        parser.print_help()
        return
    
    # Execute command
    commands = {
        'encode': encode_command,
        'decode': decode_command,
        'analyze': analyze_command,
        'create': create_command,
        'benchmark': benchmark_command
    }
    
    if args.command in commands:
        success = commands[args.command](args)
        sys.exit(0 if success else 1)
    else:
        print(f"❌ Unknown command: {args.command}")
        parser.print_help()
        sys.exit(1)

if __name__ == '__main__':
    main()
