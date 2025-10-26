from flask import Flask, render_template, request, send_file, flash, redirect, url_for, jsonify
from markupsafe import Markup
import os
from pathlib import Path
from datetime import datetime

# Add project root to path
project_root = Path(__file__).parent
import sys
sys.path.insert(0, str(project_root))

try:
    from detector.core import PlagiarismDetector
except ImportError as e:
    print(f"Error importing PlagiarismDetector: {e}")
    # Create a mock detector for development
    class MockPlagiarismDetector:
        def check_plagiarism_online(self, file_path):
            return [{"Matched Text": "Sample matched text", "Source": "https://duckduckgo.com", "Type": "Online Source", "Similarity": "85%"}]
        def get_quota_info(self):
            return {"used": 0, "remaining": 10000, "total": 10000, "percentage": 0}
        def check_plagiarism_local_only(self, file_path):
            return []
    detector = MockPlagiarismDetector()
else:
    detector = PlagiarismDetector()

app = Flask(__name__)
app.secret_key = 'plagiarism-detector-secret-key-2024'

UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'txt', 'pdf', 'docx'}
MAX_FILE_SIZE = 16 * 1024 * 1024  # 16MB

# Create directories if they don't exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    """Main page with usage information"""
    try:
        quota = detector.get_quota_info()
    except Exception as e:
        quota = {"used": 0, "remaining": 10000, "total": 10000, "percentage": 0}
    return render_template('index.html', quota=quota)

@app.route('/upload', methods=['POST'])
def upload_file():
    """Handle file upload and plagiarism checking - SIMPLIFIED"""
    if 'file' not in request.files:
        flash('⚠️ No file uploaded!', 'error')
        return redirect(url_for('index'))
    
    file = request.files['file']
    
    if file.filename == '':
        flash('⚠️ No file selected!', 'error')
        return redirect(url_for('index'))
    
    if not allowed_file(file.filename):
        flash('❌ Invalid file type! Please upload .txt, .pdf, or .docx files.', 'error')
        return redirect(url_for('index'))
    
    # Check if user wants local-only check
    check_local_only = request.form.get('local_only') == 'true'
    
    # Create safe filename and save file
    safe_name = "".join(c for c in file.filename if c.isalnum() or c in (' ', '-', '_', '.')).rstrip()
    filepath = os.path.join(UPLOAD_FOLDER, safe_name)
    
    try:
        file.save(filepath)
    except Exception as e:
        flash(f'❌ Error saving file: {str(e)}', 'error')
        return redirect(url_for('index'))
    
    # Check plagiarism
    try:
        if check_local_only:
            flash('🔍 Running local file comparison...', 'info')
            report = detector.check_plagiarism_local_only(filepath)
        else:
            flash('🔍 Searching online with DuckDuckGo...', 'info')
            report = detector.check_plagiarism_online(filepath)
            
    except Exception as e:
        flash(f'❌ Error during plagiarism check: {str(e)}', 'error')
        # Clean up uploaded file
        try:
            os.remove(filepath)
        except:
            pass
        return redirect(url_for('index'))
    
    # Clean up uploaded file
    try:
        os.remove(filepath)
    except:
        pass
    
    # Get updated usage after processing
    try:
        updated_quota = detector.get_quota_info()
    except Exception as e:
        updated_quota = {"used": 0, "remaining": 10000, "total": 10000, "percentage": 0}
    
    # Handle no plagiarism found
    if not report:
        message = "✅ No plagiarism found! Your document appears to be original."
        if check_local_only:
            message = "✅ No matches found in local files."
        
        return render_template('index.html', 
                             message=message,
                             quota=updated_quota)
    
    # Create result table
    table_html = """
    <div style="overflow-x: auto;">
    <table class='table'>
        <thead>
            <tr><th>#</th><th>Matched Text</th><th>Source</th><th>Similarity</th><th>Type</th></tr>
        </thead>
        <tbody>
    """
    
    for i, r in enumerate(report, 1):
        matched_text = r.get('Matched Text', 'N/A')
        source = r.get('Source', 'N/A')
        similarity = r.get('Similarity', 'N/A')
        match_type = r.get('Type', 'Online Source')
        
        # Truncate long text for display
        display_text = matched_text[:150] + '...' if len(matched_text) > 150 else matched_text
        
        table_html += f"""
        <tr>
            <td>{i}</td>
            <td><span class='highlight'>{Markup.escape(display_text)}</span></td>
            <td>
        """
        
        # Make source clickable if it's a URL
        if source.startswith('http'):
            table_html += f'<a href="{source}" target="_blank" rel="noopener noreferrer">{source[:80]}...</a>'
        else:
            table_html += f'{Markup.escape(source)}'
        
        table_html += f"""</td>
            <td><span class='similarity'>{similarity}</span></td>
            <td><span class='match-type'>{match_type}</span></td>
        </tr>
        """
    
    table_html += "</tbody></table></div>"
    
    return render_template('index.html',
                         message="🔍 Plagiarism Check Complete!",
                         table=Markup(table_html),
                         quota=updated_quota)

if __name__ == '__main__':
    print("Starting Plagiarism Detector with DuckDuckGo...")
    print("✅ FREE & UNLIMITED searches!")
    app.run(debug=True, host='0.0.0.0', port=5000)