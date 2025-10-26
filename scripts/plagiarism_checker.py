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

    file_path = input("Enter file path (.txt, .pdf, .docx): ").strip()

    # Check if file exists
    if not os.path.exists(file_path):
        print("❌ File not found! Please check the path and try again.")
        sys.exit(1)

    print("\n🔍 Checking plagiarism... Please wait...\n")

    try:
        report = detector.check_plagiarism_online(file_path)
    except Exception as e:
        print(f"⚠️ Error while checking plagiarism: {e}")
        sys.exit(1)

    # Print formatted report
    print("\n📄 Plagiarism Report:\n" + "=" * 50)
    if not report:
        print("✅ No plagiarism detected!")
    else:
        for i, r in enumerate(report, 1):
            matched_text = r.get('Matched Text', 'N/A')
            source = r.get('Source', 'N/A')
            similarity = r.get('Similarity', 'N/A')
            print(f"\n🔸 Match {i}:")
            print(f"   📝 Text: {matched_text}")
            print(f"   🌐 Source: {source}")
            if similarity != 'N/A':
                print(f"   📊 Similarity: {similarity}")

    print("\n✅ Process completed.")

if __name__ == "__main__":
    main()