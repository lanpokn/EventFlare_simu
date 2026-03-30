#!/usr/bin/env python3
"""
Verify the center position fix by checking code logic.
This doesn't require running the full pipeline.
"""

import os
import sys

def check_code_fix():
    """Check if the fix has been properly applied to the source code."""
    print("🔍 Verifying Center Position Fix")
    print("=" * 60)

    fix_file = "src/flare_synthesis.py"

    if not os.path.exists(fix_file):
        print(f"❌ File not found: {fix_file}")
        return False

    with open(fix_file, 'r') as f:
        content = f.read()

    # Check for the fixed code pattern
    checks = [
        ("self.flare_position_mode = config.get('flare_position_mode'",
         "✅ Step 1: Reading flare_position_mode from config"),

        ("if self.flare_position_mode == 'center':",
         "✅ Step 2: Checking for center mode in transforms"),

        ("if self.flare_position_mode == 'center':\n                # center模式：极小运动",
         "✅ Step 3: Center mode in movement path generation"),

        ("if self.flare_position_mode == 'center':\n                # center模式：起始位置在画面中心附近",
         "✅ Step 4: Center mode in position range"),

        ("elif self.flare_position_mode == 'center':\n                    # center模式：无额外偏移",
         "✅ Step 5: Center mode NO offset (KEY FIX!)"),
    ]

    all_passed = True
    for pattern, description in checks:
        if pattern in content:
            print(f"   {description}")
        else:
            print(f"   ❌ MISSING: {description}")
            all_passed = False

    print("\n" + "=" * 60)

    if all_passed:
        print("🎉 All fixes verified in source code!")
        print("\n📋 Summary of Changes:")
        print("   1. Added flare_position_mode config reading (line ~55)")
        print("   2. Modified _init_flare_transforms to support center mode (line ~83)")
        print("   3. Modified _generate_realistic_movement_path for center positioning (line ~691)")
        print("   4. Fixed offset logic in generate_flickering_video_frames (line ~927)")
        print("\n🎯 Expected Behavior:")
        print("   - center mode: Flare at (320±64, 240±48), max 20px movement, NO -200 offset")
        print("   - upper mode:  Flare at top 1/3 (y<200), max 60px movement, -200 offset")
        print("   - random mode: Flare anywhere, max 100px movement, -100 offset")
        return True
    else:
        print("❌ Some fixes are missing!")
        return False

if __name__ == '__main__':
    success = check_code_fix()
    sys.exit(0 if success else 1)
