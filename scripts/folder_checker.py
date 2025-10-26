import sys
import os
from pathlib import Path

# Add project root to path (go up one level from scripts folder)
project_root = Path(__file__).parent.parent  # Changed from .parent to .parent.parent
sys.path.insert(0, str(project_root))

try:
    from detector.core import PlagiarismDetector
except ImportError as e:
    print(f"❌ Error importing PlagiarismDetector: {e}")
    print("Make sure you're running from the project root and all dependencies are installed")
    sys.exit(1)

def main():
    detector = PlagiarismDetector()
    
    folder_path = input("Enter folder path: ").strip()
    
    # Check if folder exists
    if not os.path.exists(folder_path):
        print("❌ Folder not found! Please check the path and try again.")
        return
    
    if not os.path.isdir(folder_path):
        print("❌ Path is not a directory!")
        return
    
    print(f"\n🔍 Checking folder: {folder_path}")
    detector.check_folder(folder_path)

if __name__ == "__main__":
    main()