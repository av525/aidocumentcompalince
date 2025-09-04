import requests
import json
import time
from pathlib import Path

class DocumentComplianceClient:
    def __init__(self, base_url="http://localhost:5050"):
        self.base_url = base_url

    def check_health(self):
        """Check if the service is running"""
        try:
            response = requests.get(f"{self.base_url}/health", timeout=5)
            return response.status_code == 200
        except requests.exceptions.RequestException:
            return False

    def get_guidelines(self):
        """Get default guidelines"""
        try:
            response = requests.get(f"{self.base_url}/guidelines")
            if response.status_code == 200:
                return response.json()["guidelines"]
            return None
        except requests.exceptions.RequestException as e:
            print(f"Error getting guidelines: {e}")
            return None

    def analyze_document(self, file_path, custom_guidelines=None):
        """Upload and analyze document"""
        try:
            if not Path(file_path).exists():
                print(f"File not found: {file_path}")
                return None

            print(f"Uploading {file_path} for analysis...")
            
            with open(file_path, 'rb') as file:
                files = {'file': (Path(file_path).name, file, 'application/octet-stream')}
                data = {}
                
                if custom_guidelines:
                    data['guidelines'] = '\n'.join(custom_guidelines)
                
                response = requests.post(
                    f"{self.base_url}/upload", 
                    files=files, 
                    data=data,
                    timeout=60
                )
                
                print(f"Response status code: {response.status_code}")
                print(f"Response headers: {dict(response.headers)}")
                
                if response.status_code == 200:
                    return response.json()
                else:
                    try:
                        error_data = response.json()
                        print(f"Upload failed: {error_data.get('error', 'Unknown error')}")
                    except:
                        print(f"Upload failed with status {response.status_code}: {response.text}")
                    return None
                    
        except requests.exceptions.RequestException as e:
            print(f"Error analyzing document: {e}")
            return None

    def download_corrected_document(self, session_id, output_path):
        """Download corrected document"""
        try:
            response = requests.get(f"{self.base_url}/download/{session_id}")
            
            if response.status_code == 200:
                with open(output_path, 'wb') as f:
                    f.write(response.content)
                print(f"Corrected document saved to: {output_path}")
                return True
            else:
                try:
                    error_data = response.json()
                    print(f"Download failed: {error_data.get('error', 'Unknown error')}")
                except:
                    print(f"Download failed with status {response.status_code}")
                return False
                
        except requests.exceptions.RequestException as e:
            print(f"Error downloading document: {e}")
            return False

def create_sample_documents():
    """Create sample documents for testing"""
    
    # Create a sample text document with common issues
    sample_text = """Document Compliance Testing

this document is for testing the compliance system. it has several issues that needs to be fixed.

The sentences is not properly structured, and there's grammar mistakes. Some sentences are too long and contains multiple ideas that should be separated into different sentences for better readability and understanding.

passive voice are used frequently in this document which makes it less direct and engaging for readers.

There is also inconsistent tense usage throughout the document, some parts use present tense while others using past tense without proper reason.

punctuation marks is sometimes missing or incorrectly placed; this affects the flow and understanding of the content.

The document also contains run-on sentences that goes on and on without proper breaks, making it difficult for readers to follow the main points and understand the key information that is being presented in a clear and concise manner."""
    
    # Save as text file
    sample_file = "sample_document.txt"
    with open(sample_file, "w", encoding='utf-8') as f:
        f.write(sample_text)
    
    print(f"Sample document created: {sample_file}")
    return sample_file

def display_analysis_results(results):
    """Display analysis results in a formatted way"""
    print("\n" + "="*50)
    print("DOCUMENT COMPLIANCE ANALYSIS RESULTS")
    print("="*50)
    
    report = results.get('compliance_report', {})
    
    print(f"\nOverall Compliance Score: {report.get('overall_score', 'N/A')}/100")
    print(f"Document: {results.get('filename', 'Unknown')}")
    print(f"Analysis Time: {results.get('analysis_timestamp', 'N/A')}")
    
    print(f"\nOriginal Length: {results.get('original_length', 'N/A')} characters")
    print(f"Corrected Length: {results.get('corrected_length', 'N/A')} characters")
    
    issues = report.get('issues_found', [])
    if issues:
        print(f"\nIssues Found ({len(issues)}):")
        for i, issue in enumerate(issues, 1):
            print(f"  {i}. {issue}")
    
    compliant_areas = report.get('compliant_areas', [])
    if compliant_areas:
        print(f"\nCompliant Areas ({len(compliant_areas)}):")
        for i, area in enumerate(compliant_areas, 1):
            print(f"  {i}. {area}")
    
    recommendations = report.get('recommendations', [])
    if recommendations:
        print(f"\nRecommendations ({len(recommendations)}):")
        for i, rec in enumerate(recommendations, 1):
            print(f"  {i}. {rec}")
    
    if results.get('errors'):
        print(f"\nProcessing Errors:")
        for error in results['errors']:
            print(f"  - {error}")
    
    print("\n" + "="*50)

def main():
    """Main demonstration function"""
    print("Document Compliance System - Client Demo")
    print("======================================")
    
    client = DocumentComplianceClient()
    
    # Check if service is running
    print("Checking service health...")
    if not client.check_health():
        print("❌ Service is not running. Please start the Flask app first.")
        print("Run: python doc_comp.py")
        return
    
    print("✅ Service is running!")
    
    # Get default guidelines
    print("\nFetching default guidelines...")
    guidelines = client.get_guidelines()
    if guidelines:
        print("✅ Guidelines retrieved:")
        for i, guideline in enumerate(guidelines, 1):
            print(f"  {i}. {guideline}")
    else:
        print("❌ Failed to get guidelines")
        return
    
    # Create sample document
    print("\nCreating sample document...")
    sample_file = create_sample_documents()
    
    # Option 1: Use default guidelines
    print("\n" + "-"*40)
    print("OPTION 1: Using Default Guidelines")
    print("-"*40)
    
    results = client.analyze_document(sample_file)
    if results:
        display_analysis_results(results)
        session_id = results.get('session_id')
        
        # Download corrected version
        if session_id:
            output_file = "corrected_document_default.txt"
            if client.download_corrected_document(session_id, output_file):
                print(f"✅ Corrected document downloaded: {output_file}")
            else:
                print("❌ Failed to download corrected document")
    else:
        print("❌ Analysis failed")
        return
    
    # Option 2: Use custom guidelines
    print("\n" + "-"*40)
    print("OPTION 2: Using Custom Guidelines")
    print("-"*40)
    
    custom_guidelines = [
        "Use active voice exclusively",
        "Keep sentences under 20 words",
        "Use simple vocabulary",
        "Avoid technical jargon",
        "Start each paragraph with a topic sentence",
        "Use parallel structure in lists"
    ]
    
    print("Custom guidelines:")
    for i, guideline in enumerate(custom_guidelines, 1):
        print(f"  {i}. {guideline}")
    
    results = client.analyze_document(sample_file, custom_guidelines)
    if results:
        display_analysis_results(results)
        session_id = results.get('session_id')
        
        # Download corrected version
        if session_id:
            output_file = "corrected_document_custom.txt"
            if client.download_corrected_document(session_id, output_file):
                print(f"✅ Corrected document downloaded: {output_file}")
            else:
                print("❌ Failed to download corrected document")
    
    # Compare original and corrected versions
    print("\n" + "-"*40)
    print("COMPARISON: Original vs Corrected")
    print("-"*40)
    
    try:
        with open(sample_file, 'r', encoding='utf-8') as f:
            original = f.read()
        
        # Try to read the corrected file
        corrected_file = "corrected_document_default.txt"
        if Path(corrected_file).exists():
            with open(corrected_file, 'r', encoding='utf-8') as f:
                corrected = f.read()
            
            print("\nORIGINAL (first 200 chars):")
            print(original[:200] + "..." if len(original) > 200 else original)
            
            print("\nCORRECTED (first 200 chars):")
            print(corrected[:200] + "..." if len(corrected) > 200 else corrected)
            
            print(f"\nLength change: {len(original)} → {len(corrected)} characters")
        else:
            print("Corrected file not available for comparison")
        
    except Exception as e:
        print(f"Could not compare files: {e}")
    
    print("\n" + "="*50)
    print("Demo completed!")
    print("Files created:")
    print("- sample_document.txt (original)")
    if Path("corrected_document_default.txt").exists():
        print("- corrected_document_default.txt (corrected with default guidelines)")
    if Path("corrected_document_custom.txt").exists():
        print("- corrected_document_custom.txt (corrected with custom guidelines)")
    print("="*50)

def interactive_mode():
    """Interactive mode for testing with user files"""
    print("\n" + "="*50)
    print("INTERACTIVE MODE")
    print("="*50)
    
    client = DocumentComplianceClient()
    
    if not client.check_health():
        print("❌ Service is not running. Please start the Flask app first.")
        return
    
    while True:
        print("\nOptions:")
        print("1. Analyze a document")
        print("2. View default guidelines")
        print("3. Exit")
        
        choice = input("\nEnter your choice (1-3): ").strip()
        
        if choice == '1':
            file_path = input("Enter path to your document (PDF/DOCX/TXT): ").strip()
            
            if not Path(file_path).exists():
                print(f"❌ File not found: {file_path}")
                continue
            
            use_custom = input("Use custom guidelines? (y/n): ").strip().lower() == 'y'
            custom_guidelines = None
            
            if use_custom:
                print("Enter custom guidelines (one per line, empty line to finish):")
                custom_guidelines = []
                while True:
                    guideline = input().strip()
                    if not guideline:
                        break
                    custom_guidelines.append(guideline)
            
            results = client.analyze_document(file_path, custom_guidelines)
            if results:
                display_analysis_results(results)
                
                download = input("\nDownload corrected version? (y/n): ").strip().lower() == 'y'
                if download:
                    output_path = input("Enter output path (default: corrected_document.txt): ").strip()
                    if not output_path:
                        output_path = "corrected_document.txt"
                    
                    session_id = results.get('session_id')
                    if session_id:
                        client.download_corrected_document(session_id, output_path)
        
        elif choice == '2':
            guidelines = client.get_guidelines()
            if guidelines:
                print("\nDefault Guidelines:")
                for i, guideline in enumerate(guidelines, 1):
                    print(f"  {i}. {guideline}")
        
        elif choice == '3':
            print("Goodbye!")
            break
        
        else:
            print("Invalid choice. Please try again.")

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--interactive":
        interactive_mode()
    else:
        main()