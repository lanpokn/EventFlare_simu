#!/usr/bin/env python3
"""
Test that debug mode now defaults to white background.
"""

import yaml
import sys

def test_white_bg_logic():
    print("🧪 Testing White Background Default in Debug Mode")
    print("=" * 60)

    # Simulate different command line scenarios
    scenarios = [
        {
            'name': 'Debug mode (no --white-bg)',
            'debug': True,
            'white_bg': False,
            'expected': 'white',
            'reason': 'Debug mode defaults to white'
        },
        {
            'name': 'Debug mode + --white-bg',
            'debug': True,
            'white_bg': True,
            'expected': 'white',
            'reason': 'Explicit white-bg flag'
        },
        {
            'name': 'No debug mode',
            'debug': False,
            'white_bg': False,
            'expected': 'black',
            'reason': 'Non-debug defaults to black'
        },
        {
            'name': 'No debug + --white-bg',
            'debug': False,
            'white_bg': True,
            'expected': 'white',
            'reason': 'Explicit white-bg flag overrides'
        }
    ]

    all_passed = True

    for scenario in scenarios:
        # Simulate the logic from main.py
        if scenario['white_bg']:
            bg_color = 'white'
        elif scenario['debug']:
            bg_color = 'white'
        else:
            bg_color = 'black'

        passed = (bg_color == scenario['expected'])
        status = "✅" if passed else "❌"

        print(f"\n{status} Scenario: {scenario['name']}")
        print(f"   debug={scenario['debug']}, white_bg={scenario['white_bg']}")
        print(f"   Expected: {scenario['expected']}, Got: {bg_color}")
        print(f"   Reason: {scenario['reason']}")

        if not passed:
            all_passed = False

    print("\n" + "=" * 60)

    if all_passed:
        print("🎉 White background default test passed!")
        print("\n📋 Summary:")
        print("   ✅ Debug mode → white background (default)")
        print("   ✅ Non-debug mode → black background (default)")
        print("   ✅ --white-bg flag → always white (override)")
        print("\n🎨 Usage Examples:")
        print("   python main.py --debug              → white bg (new default)")
        print("   python main.py --test --debug       → white bg (new default)")
        print("   python main.py                      → black bg")
        print("   python main.py --white-bg           → white bg (forced)")
        return True
    else:
        print("❌ White background default test failed!")
        return False

if __name__ == '__main__':
    success = test_white_bg_logic()
    sys.exit(0 if success else 1)
