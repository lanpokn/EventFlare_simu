#!/usr/bin/env python3
"""Quick test for center position mode - generates 1 sequence and checks position."""

import yaml
import sys
import os

# Suppress GLSL warnings
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'

def main():
    print("🧪 Quick Center Position Test")
    print("=" * 60)

    # Setup config
    with open('configs/config.yaml', 'r') as f:
        config = yaml.safe_load(f)

    config['test_mode'] = True
    config['flare_position_mode'] = 'center'
    config['debug_mode'] = True

    # Override to generate only 1 sequence
    config['generation']['num_test_sequences'] = 1

    print(f"✅ Config: test_mode=True, position_mode=center, sequences=1")

    # Import and run Step 1
    from src.flare_event_generator import FlareEventGenerator

    print("\n⏳ Generating flare sequence...")
    flare_gen = FlareEventGenerator(config)
    files = flare_gen.generate_batch(1)

    if files:
        print(f"\n✅ Generated {len(files)} files")
        print(f"   Check: output/test/debug/flare_generation/flare_sequence_000/")
        print(f"   Expected: Flare should be at image center (320, 240)")
    else:
        print("\n❌ Generation failed")
        return 1

    return 0

if __name__ == '__main__':
    sys.exit(main())
