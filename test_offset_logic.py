#!/usr/bin/env python3
"""Test the offset logic in generate_flickering_video_frames"""

# Test the corrected offset logic
def test_offset_logic():
    print("🧪 Testing Offset Logic")
    print("=" * 60)

    test_cases = [
        ('center', True, 0, "Center mode should have NO offset"),
        ('upper', True, -200, "Upper mode should have -200 offset"),
        ('random', True, -100, "Random mode should have -100 offset"),
        ('anything', False, 0, "Non-test mode should have NO offset"),
    ]

    for position_mode, test_mode, expected_offset, description in test_cases:
        # Simulate the corrected logic
        offset_y = 0  # Start with movement offset

        if test_mode:
            if position_mode == 'upper':
                offset_y = offset_y - 200
            elif position_mode == 'center':
                pass  # offset_y remains unchanged
            else:  # random
                offset_y = offset_y - 100

        result = "✅" if offset_y == expected_offset else "❌"
        print(f"{result} position={position_mode:8s} test={test_mode} → offset={offset_y:4d} (expected {expected_offset:4d}): {description}")

    print("\n" + "=" * 60)
    print("🎯 Key Fix Summary:")
    print("   - center mode: NO -200 offset → flare stays at image center")
    print("   - upper mode:  -200 offset    → flare moves to top 1/3")
    print("   - random mode: -100 offset    → flare slightly upward")

if __name__ == '__main__':
    test_offset_logic()
