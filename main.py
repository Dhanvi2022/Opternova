#!/usr/bin/env python3
import sys
import traceback
from internship_auto_applier import InternshipAutoApplier

def main():
    """Main entry point for the application"""
    try:
        print("🚀 Starting Internship Auto Applier...")
        print("=" * 50)

        # Initialize and run the auto applier
        applier = InternshipAutoApplier()
        applier.run()

        print("\n" + "=" * 50)
        print("✅ Application process completed!")

    except KeyboardInterrupt:
        print("\n⚠️ Process interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Fatal error occurred: {e}")
        print("\nFull traceback:")
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()