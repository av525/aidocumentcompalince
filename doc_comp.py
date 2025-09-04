import os
from flask import Flask, request, jsonify, send_file
from werkzeug.utils import secure_filename
import tempfile
import io
from typing import Dict, Any, List
import json
from datetime import datetime
from dotenv import load_dotenv, find_dotenv
load_dotenv(find_dotenv(), override=True)

# Document processing
import PyPDF2
from docx import Document as DocxDocument
import mammoth

# LangGraph and Azure OpenAI
from langgraph.graph import StateGraph, END
from typing_extensions import TypedDict
from langchain_openai import AzureChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage

# Initialize Flask app
app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Azure OpenAI Configuration
AZURE_OPENAI_API_KEY = os.getenv("AZURE_OPENAI_API_KEY")
AZURE_OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT")
AZURE_OPENAI_API_VERSION = "2024-02-15-preview"
AZURE_DEPLOYMENT_NAME = os.getenv("AZURE_DEPLOYMENT_NAME", "gpt-4")

# Initialize Azure OpenAI
llm = AzureChatOpenAI(
    azure_endpoint=AZURE_OPENAI_ENDPOINT,
    api_key=AZURE_OPENAI_API_KEY,
    api_version=AZURE_OPENAI_API_VERSION,
    azure_deployment=AZURE_DEPLOYMENT_NAME,
    temperature=0.3
)

# Define state for LangGraph
class DocumentState(TypedDict):
    content: str
    guidelines: List[str]
    compliance_report: Dict[str, Any]
    corrected_content: str
    errors: List[str]

# English Guidelines
DEFAULT_GUIDELINES = [
    "Use clear and concise sentences",
    "Avoid passive voice when possible",
    "Check grammar and spelling",
    "Use proper punctuation",
    "Maintain consistent tense",
    "Avoid run-on sentences",
    "Use appropriate vocabulary",
    "Ensure subject-verb agreement"
]

class DocumentProcessor:
    @staticmethod
    def extract_text_from_pdf(file_path: str) -> str:
        """Extract text from PDF file"""
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                text = ""
                for page in pdf_reader.pages:
                    text += page.extract_text() + "\n"
                return text
        except Exception as e:
            raise Exception(f"Error reading PDF: {str(e)}")

    @staticmethod
    def extract_text_from_docx(file_path: str) -> str:
        """Extract text from Word document"""
        try:
            with open(file_path, 'rb') as file:
                result = mammoth.extract_raw_text(file)
                return result.value
        except Exception as e:
            # Fallback to python-docx
            try:
                doc = DocxDocument(file_path)
                text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
                return text
            except Exception as e2:
                raise Exception(f"Error reading Word document: {str(e2)}")

    @staticmethod
    def extract_text_from_txt(file_path: str) -> str:
        """Extract text from TXT file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                return file.read()
        except Exception as e:
            try:
                with open(file_path, 'r', encoding='latin-1') as file:
                    return file.read()
            except Exception as e2:
                raise Exception(f"Error reading text file: {str(e2)}")

class ComplianceAgent:
    def __init__(self, llm):
        self.llm = llm
        self.graph = self._create_graph()

    def _create_graph(self) -> StateGraph:
        """Create LangGraph workflow"""
        workflow = StateGraph(DocumentState)
        
        workflow.add_node("analyze_compliance", self._analyze_compliance)
        workflow.add_node("generate_corrections", self._generate_corrections)
        
        workflow.set_entry_point("analyze_compliance")
        workflow.add_edge("analyze_compliance", "generate_corrections")
        workflow.add_edge("generate_corrections", END)
        
        return workflow.compile()

    def _analyze_compliance(self, state: DocumentState) -> DocumentState:
        """Analyze document compliance against guidelines"""
        content = state["content"]
        guidelines = state["guidelines"]
        
        prompt = f"""
        Analyze the following document for compliance with English writing guidelines:
        
        GUIDELINES:
        {chr(10).join(f"- {g}" for g in guidelines)}
        
        DOCUMENT:
        {content}
        
        Provide a detailed compliance report in JSON format with:
        - overall_score (0-100)
        - issues_found (list of specific issues)
        - compliant_areas (list of areas that are good)
        - recommendations (list of improvement suggestions)
        
        Respond with valid JSON only.
        """
        
        try:
            response = self.llm.invoke([HumanMessage(content=prompt)])
            # Extract JSON from response
            response_text = response.content
            if "```json" in response_text:
                json_start = response_text.find("```json") + 7
                json_end = response_text.find("```", json_start)
                response_text = response_text[json_start:json_end].strip()
            
            compliance_report = json.loads(response_text)
            state["compliance_report"] = compliance_report
            
        except Exception as e:
            state["compliance_report"] = {
                "overall_score": 0,
                "issues_found": [f"Error analyzing document: {str(e)}"],
                "compliant_areas": [],
                "recommendations": ["Please check document format and try again"]
            }
            state["errors"].append(f"Compliance analysis error: {str(e)}")
        
        return state

    def _generate_corrections(self, state: DocumentState) -> DocumentState:
        """Generate corrected version of the document"""
        content = state["content"]
        compliance_report = state["compliance_report"]
        guidelines = state["guidelines"]
        
        if compliance_report.get("overall_score", 0) >= 80:
            state["corrected_content"] = content
            return state
        
        prompt = f"""
        Rewrite the following document to comply with the English writing guidelines:
        
        GUIDELINES:
        {chr(10).join(f"- {g}" for g in guidelines)}
        
        ISSUES FOUND:
        {chr(10).join(f"- {issue}" for issue in compliance_report.get("issues_found", []))}
        
        ORIGINAL DOCUMENT:
        {content}
        
        Please provide the corrected version that addresses all the issues while maintaining the original meaning and structure.
        """
        
        try:
            response = self.llm.invoke([HumanMessage(content=prompt)])
            state["corrected_content"] = response.content
        except Exception as e:
            state["corrected_content"] = content
            state["errors"].append(f"Correction generation error: {str(e)}")
        
        return state

    def process_document(self, content: str, guidelines: List[str] = None) -> Dict[str, Any]:
        """Process document through the compliance workflow"""
        if guidelines is None:
            guidelines = DEFAULT_GUIDELINES
        
        initial_state = DocumentState(
            content=content,
            guidelines=guidelines,
            compliance_report={},
            corrected_content="",
            errors=[]
        )
        
        final_state = self.graph.invoke(initial_state)
        return final_state

# Initialize compliance agent
compliance_agent = ComplianceAgent(llm)

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({"status": "healthy", "timestamp": datetime.now().isoformat()})

@app.route('/upload', methods=['POST'])
def upload_document():
    """Upload and analyze document"""
    try:
        print(f"Received upload request")
        print(f"Files in request: {list(request.files.keys())}")
        print(f"Form data: {dict(request.form)}")
        
        if 'file' not in request.files:
            print("No file in request.files")
            return jsonify({"error": "No file provided"}), 400
        
        file = request.files['file']
        if file.filename == '':
            print("Empty filename")
            return jsonify({"error": "No file selected"}), 400
        
        print(f"Processing file: {file.filename}")
        
        # Validate file type - Allow more file types including .txt for testing
        allowed_extensions = {'.pdf', '.docx', '.doc', '.txt'}
        file_ext = os.path.splitext(file.filename.lower())[1]
        print(f"File extension: {file_ext}")
        
        if file_ext not in allowed_extensions:
            return jsonify({
                "error": f"Unsupported file type '{file_ext}'. Please upload PDF, Word documents, or text files."
            }), 400
        
        # Save file temporarily
        filename = secure_filename(file.filename)
        print(f"Secured filename: {filename}")
        
        with tempfile.NamedTemporaryFile(delete=False, suffix=file_ext) as temp_file:
            file.save(temp_file.name)
            temp_file_path = temp_file.name
            print(f"Saved to temporary file: {temp_file_path}")
        
        try:
            # Extract text based on file type
            print(f"Extracting text from {file_ext} file")
            if file_ext == '.pdf':
                content = DocumentProcessor.extract_text_from_pdf(temp_file_path)
            elif file_ext in ['.docx', '.doc']:
                content = DocumentProcessor.extract_text_from_docx(temp_file_path)
            else:  # .txt
                content = DocumentProcessor.extract_text_from_txt(temp_file_path)
            
            print(f"Extracted content length: {len(content)}")
            print(f"Content preview: {content[:200]}...")
            
            if not content.strip():
                return jsonify({"error": "No text content found in the document"}), 400
            
            # Get custom guidelines if provided
            custom_guidelines = request.form.get('guidelines')
            if custom_guidelines:
                guidelines = [g.strip() for g in custom_guidelines.split('\n') if g.strip()]
                print(f"Using custom guidelines: {len(guidelines)} items")
            else:
                guidelines = DEFAULT_GUIDELINES
                print("Using default guidelines")
            
            # Process document
            print("Starting document processing...")
            result = compliance_agent.process_document(content, guidelines)
            print("Document processing completed")
            
            # Prepare response
            response_data = {
                "filename": filename,
                "analysis_timestamp": datetime.now().isoformat(),
                "compliance_report": result["compliance_report"],
                "original_length": len(content),
                "corrected_length": len(result["corrected_content"]),
                "guidelines_used": result["guidelines"],
                "errors": result["errors"]
            }
            
            # Store results temporarily for download (in production, use a database)
            session_id = f"session_{abs(hash(content + str(datetime.now())))}"
            temp_results[session_id] = {
                "original_content": content,
                "corrected_content": result["corrected_content"],
                "filename": filename
            }
            response_data["session_id"] = session_id
            
            print(f"Analysis completed successfully. Session ID: {session_id}")
            return jsonify(response_data)
            
        finally:
            # Clean up temporary file
            try:
                os.unlink(temp_file_path)
                print(f"Cleaned up temporary file: {temp_file_path}")
            except:
                pass
    
    except Exception as e:
        print(f"Error in upload_document: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": f"Processing failed: {str(e)}"}), 500

@app.route('/download/<session_id>', methods=['GET'])
def download_corrected_document(session_id):
    """Download corrected document"""
    try:
        if session_id not in temp_results:
            return jsonify({"error": "Session not found or expired"}), 404
        
        session_data = temp_results[session_id]
        corrected_content = session_data["corrected_content"]
        original_filename = session_data["filename"]
        
        # Create a text file with corrected content
        filename_without_ext = os.path.splitext(original_filename)[0]
        new_filename = f"{filename_without_ext}_corrected.txt"
        
        # Create file-like object
        file_obj = io.StringIO(corrected_content)
        file_bytes = io.BytesIO(file_obj.getvalue().encode('utf-8'))
        
        return send_file(
            file_bytes,
            as_attachment=True,
            download_name=new_filename,
            mimetype='text/plain'
        )
        
    except Exception as e:
        return jsonify({"error": f"Download failed: {str(e)}"}), 500

@app.route('/guidelines', methods=['GET'])
def get_default_guidelines():
    """Get default English guidelines"""
    return jsonify({"guidelines": DEFAULT_GUIDELINES})

# Temporary storage for results (in production, use a database)
temp_results = {}

if __name__ == '__main__':
    # Check required environment variables
    required_vars = ["AZURE_OPENAI_API_KEY", "AZURE_OPENAI_ENDPOINT"]
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    
    if missing_vars:
        print(f"Error: Missing required environment variables: {', '.join(missing_vars)}")
        print("Please set these environment variables before running the application.")
        exit(1)
    
    print("Starting Document Compliance System...")
    print(f"Using Azure OpenAI deployment: {AZURE_DEPLOYMENT_NAME}")
    app.run(debug=True, host='0.0.0.0', port=5050)