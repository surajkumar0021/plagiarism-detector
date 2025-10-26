import os
import time
import json
import requests
from pathlib import Path
from datetime import datetime

# Remove Google API credentials - we don't need them anymore
# DUCKDUCKGO_API = "FREE_NO_KEY_NEEDED"

# API Management (DuckDuckGo has no quotas)
DAILY_QUOTA = 10000  # Very high since DuckDuckGo is free
quota_used_today = 0
last_reset_date = datetime.now().date()

# Try to import required modules
try:
    import docx
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False
    print("[INFO] python-docx not installed. DOCX files will not be supported.")

try:
    import PyPDF2
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False
    print("[INFO] PyPDF2 not installed. PDF files will not be supported.")

def check_quota_reset():
    """Reset daily quota if it's a new day"""
    global quota_used_today, last_reset_date
    today = datetime.now().date()
    
    if today > last_reset_date:
        quota_used_today = 0
        last_reset_date = today
        print(f"[QUOTA] Daily usage reset.")

def get_quota_status():
    """Get current quota status - SIMPLIFIED"""
    check_quota_reset()
    remaining = max(0, DAILY_QUOTA - quota_used_today)
    percentage = (quota_used_today / DAILY_QUOTA) * 100
    
    return {
        'used': quota_used_today,
        'remaining': remaining,
        'total': DAILY_QUOTA,
        'percentage': min(100, percentage)
    }

def update_quota_usage(count=1):
    """Update usage counter"""
    global quota_used_today
    quota_used_today += count

def extract_text_from_file(file_path):
    """Extract text from txt, pdf, or docx files"""
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")
    
    ext = os.path.splitext(file_path)[1].lower()
    text = ""

    try:
        if ext == ".txt":
            with open(file_path, "r", encoding='utf-8', errors='ignore') as f:
                text = f.read()

        elif ext == ".pdf":
            if not PDF_AVAILABLE:
                raise ImportError("PyPDF2 not installed. Cannot read PDF files.")
            with open(file_path, "rb") as f:
                reader = PyPDF2.PdfReader(f)
                for page in reader.pages:
                    page_text = page.extract_text()
                    text += page_text if page_text else ""

        elif ext == ".docx":
            if not DOCX_AVAILABLE:
                raise ImportError("python-docx not installed. Cannot read DOCX files.")
            doc = docx.Document(file_path)
            for para in doc.paragraphs:
                if para.text.strip():
                    text += para.text + "\n"
        else:
            raise ValueError("Unsupported file format. Please use .txt, .pdf, or .docx")
            
    except Exception as e:
        raise Exception(f"Error reading file {file_path}: {str(e)}")

    return text.strip()

class PlagiarismDetector:
    def __init__(self):
        self.local_documents = []
        self.load_local_corpus()
        print("[INFO] Plagiarism Detector Initialized with DuckDuckGo API")

    def load_local_corpus(self):
        """Load local documents for comparison"""
        local_corpus_path = Path('data/corpus')
        if local_corpus_path.exists():
            for file_path in local_corpus_path.glob('**/*.txt'):
                try:
                    text = extract_text_from_file(str(file_path))
                    self.local_documents.append({
                        'file_name': file_path.name,
                        'content': text,
                        'path': str(file_path)
                    })
                except Exception as e:
                    print(f"[WARNING] Could not load {file_path.name}: {e}")

    def split_into_sentences(self, text, max_sentences=50):
        """Split text into sentences, limit for large files"""
        import re
        # Split by sentence endings
        sentences = re.split(r'[.!?]+', text)
        
        # Filter meaningful sentences
        meaningful_sentences = []
        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence) > 20:  # Only meaningful sentences
                meaningful_sentences.append(sentence)
                
        # Limit number of sentences for large files
        if len(meaningful_sentences) > max_sentences:
            print(f"[INFO] Large file detected. Limiting to {max_sentences} sentences.")
            return meaningful_sentences[:max_sentences]
        
        return meaningful_sentences

    def search_duckduckgo(self, query):
        """Search using DuckDuckGo Instant Answer API - SIMPLIFIED"""
        try:
            # DuckDuckGo Instant Answer API (FREE, no key needed)
            url = "https://api.duckduckgo.com/"
            params = {
                "q": f'"{query}"',
                "format": "json",
                "no_html": "1",
                "skip_disambig": "1"
            }
            
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            # Update usage counter
            update_quota_usage(1)
            
            results = []
            
            # Check Abstract (summary)
            if data.get("Abstract") and data["Abstract"]:
                results.append({
                    "snippet": data["Abstract"],
                    "link": data.get("AbstractURL", ""),
                    "title": data.get("Heading", "DuckDuckGo Result")
                })
            
            # Check RelatedTopics
            for topic in data.get("RelatedTopics", []):
                if topic.get("Text"):
                    results.append({
                        "snippet": topic["Text"],
                        "link": topic.get("FirstURL", ""),
                        "title": topic.get("Text", "")[:50] + "..."
                    })
            
            return results
            
        except requests.exceptions.Timeout:
            print("[ERROR] DuckDuckGo search timed out")
            return []
        except Exception as e:
            print(f"[ERROR] DuckDuckGo search failed: {e}")
            return []

    def check_similarity(self, text1, text2):
        """Check similarity between two texts"""
        import difflib
        return difflib.SequenceMatcher(None, text1.lower(), text2.lower()).ratio()

    def estimate_usage(self, text):
        """Estimate how many API calls will be needed"""
        sentences = self.split_into_sentences(text)
        return len(sentences)

    def check_plagiarism_online(self, file_path):
        """Main plagiarism detection with DuckDuckGo"""
        try:
            text = extract_text_from_file(file_path)
        except Exception as e:
            return [{
                "Matched Text": f"File processing error: {str(e)}",
                "Source": "Please check file format and try again",
                "Type": "⚠️ System Error",
                "Similarity": "N/A"
            }]
            
        if not text.strip():
            return [{
                "Matched Text": "No text content found in file",
                "Source": "Please check your document content",
                "Type": "⚠️ System Error", 
                "Similarity": "N/A"
            }]

        print("\n[INFO] Starting plagiarism check with DuckDuckGo...")
        print(f"[INFO] Document length: {len(text)} characters")
        
        # Estimate usage
        estimated_calls = self.estimate_usage(text)
        quota_status = get_quota_status()
        
        print(f"📊 USAGE ESTIMATE:")
        print(f"   • Estimated searches needed: {estimated_calls}")
        print(f"   • Remaining today: {quota_status['remaining']}/{quota_status['total']}")
        
        sentences = self.split_into_sentences(text)
        matches = []
        
        print(f"[INFO] Checking {len(sentences)} sentences...")
        
        for i, sentence in enumerate(sentences, 1):
            if len(sentence) < 25:  # Skip very short sentences
                continue
                
            current_quota = get_quota_status()
            print(f"[PROGRESS] Sentence {i}/{len(sentences)} | Used: {current_quota['used']}")
            
            # Search DuckDuckGo for this sentence
            search_results = self.search_duckduckgo(sentence)
            
            for result in search_results:
                similarity = self.check_similarity(sentence, result['snippet'])
                
                if similarity > 0.6:  # 60% similarity threshold
                    matches.append({
                        "Matched Text": sentence[:100] + "..." if len(sentence) > 100 else sentence,
                        "Source": result['link'] or "DuckDuckGo Search",
                        "Type": "🌐 Online Source",
                        "Similarity": f"{similarity:.1%}",
                        "Snippet": result['snippet'][:100] + "..." if len(result['snippet']) > 100 else result['snippet']
                    })
            
            # Small delay to be respectful to the API
            time.sleep(0.5)

        # Final usage status
        final_quota = get_quota_status()
        print(f"\n📊 USAGE SUMMARY:")
        print(f"   • Used in this check: {estimated_calls} searches")
        print(f"   • Remaining today: {final_quota['remaining']}/{final_quota['total']}")

        if matches:
            print(f"✅ Found {len(matches)} potential plagiarism matches!")
        else:
            print("✅ No plagiarism detected! Your document appears original.")
            
        return matches

    def check_plagiarism_local_only(self, file_path):
        """Check plagiarism using only local files"""
        try:
            text = extract_text_from_file(file_path)
        except Exception as e:
            return [{
                "Matched Text": f"File processing error: {str(e)}",
                "Source": "Please check file format and try again",
                "Type": "⚠️ System Error",
                "Similarity": "N/A"
            }]
            
        print("\n[INFO] Running local plagiarism check...")
        
        import difflib
        matches = []
        
        for doc in self.local_documents:
            similarity = difflib.SequenceMatcher(None, text.lower(), doc['content'].lower()).ratio()
            if similarity > 0.7:
                matches.append({
                    "Matched Text": f"Document similarity: {similarity:.1%}",
                    "Source": f"Local: {doc['file_name']}",
                    "Type": "📁 Local File",
                    "Similarity": f"{similarity:.1%}"
                })
        
        return matches

    def get_quota_info(self):
        """Get usage information for display"""
        return get_quota_status()

if __name__ == "__main__":
    detector = PlagiarismDetector()
    print("\n" + "="*50)
    print("🎯 PLAGIARISM DETECTOR WITH DUCKDUCKGO - READY!")
    print("="*50)
    quota = detector.get_quota_info()
    print(f"📊 Daily Usage: {quota['used']}/{quota['total']} searches")
    print("\nUsage:")
    print("1. Run 'python app.py' for web interface")
    print("2. Unlimited free searches with DuckDuckGo!")