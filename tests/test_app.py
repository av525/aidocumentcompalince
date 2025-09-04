import pytest
import tempfile
import os
import io
from unittest.mock import patch, MagicMock
from app import app, DocumentProcessor, ComplianceAgent

@pytest.fixture
def client():
    """Create test client"""
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client

@pytest.fixture
def sample_pdf():
    """Create sample PDF file"""
    # This would be a real PDF in practice
    with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as tmp:
        tmp.write(b'%PDF-1.4 sample content')
        return tmp.name

@pytest.fixture
def sample_text():
    """Sample text content"""
    return "This is a sample document. It has some text for testing purposes."

class TestHealthCheck:
    def test_health_endpoint(self, client):
        """Test health check endpoint"""
        response = client.get('/health')
        assert response.status_code == 200
        data = response.get_json()
        assert data['status'] == 'healthy'
        assert 'timestamp' in data

class TestDocumentProcessor:
    def test_extract_text_from_invalid_pdf(self):
        """Test PDF text extraction with invalid file"""
        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as tmp:
            tmp.write(b'not a real pdf')
            tmp_path = tmp.name
        
        with pytest.raises(Exception):
            DocumentProcessor.extract_text_from_pdf(tmp_path)
        
        os.unlink(tmp_path)

    def test_extract_text_from_invalid_docx(self):
        """Test DOCX text extraction with invalid file"""
        with tempfile.NamedTemporaryFile(suffix='.docx', delete=False) as tmp:
            tmp.write(b'not a real docx')
            tmp_path = tmp.name
        
        with pytest.raises(Exception):
            DocumentProcessor.extract_text_from_docx(tmp_path)
        
        os.unlink(tmp_path)

class TestUploadEndpoint:
    def test_upload_no_file(self, client):
        """Test upload endpoint without file"""
        response = client.post('/upload')
        assert response.status_code == 400
        data = response.get_json()
        assert 'No file provided' in data['error']

    def test_upload_empty_filename(self, client):
        """Test upload with empty filename"""
        data = {'file': (io.BytesIO(b''), '')}
        response = client.post('/upload', data=data)
        assert response.status_code == 400
        data = response.get_json()
        assert 'No file selected' in data['error']

    def test_upload_invalid_file_type(self, client):
        """Test upload with unsupported file type"""
        data = {'file': (io.BytesIO(b'test content'), 'test.txt')}
        response = client.post('/upload', data=data)
        assert response.status_code == 400
        data = response.get_json()
        assert 'Unsupported file type' in data['error']

    @patch('app.compliance_agent')
    @patch('app.DocumentProcessor.extract_text_from_pdf')
    def test_upload_pdf_success(self, mock_extract, mock_agent, client):
        """Test successful PDF upload"""
        mock_extract.return_value = "Sample document content"
        mock_agent.process_document.return_value = {
            'compliance_report': {'overall_score': 85},
            'corrected_content': "Corrected document content",
            'guidelines': ['Use clear sentences'],
            'errors': []
        }
        
        data = {'file': (io.BytesIO(b'%PDF-1.4 fake pdf'), 'test.pdf')}
        response = client.post('/upload', data=data)
        assert response.status_code == 200
        result = response.get_json()
        assert 'compliance_report' in result
        assert 'session_id' in result

class TestComplianceAgent:
    @patch('app.llm')
    def test_process_document(self, mock_llm):
        """Test document processing"""
        # Mock LLM response for compliance analysis
        mock_response = MagicMock()
        mock_response.content = '''```json
        {
            "overall_score": 75,
            "issues_found": ["Some grammar issues"],
            "compliant_areas": ["Good structure"],
            "recommendations": ["Fix grammar"]
        }
        ```'''
        mock_llm.invoke.return_value = mock_response
        
        agent = ComplianceAgent(mock_llm)
        result = agent.process_document("Test content")
        
        assert 'compliance_report' in result
        assert 'corrected_content' in result
        assert result['compliance_report']['overall_score'] == 75

class TestGuidelinesEndpoint:
    def test_get_guidelines(self, client):
        """Test guidelines endpoint"""
        response = client.get('/guidelines')
        assert response.status_code == 200
        data = response.get_json()
        assert 'guidelines' in data
        assert len(data['guidelines']) > 0

class TestDownloadEndpoint:
    def test_download_invalid_session(self, client):
        """Test download with invalid session ID"""
        response = client.get('/download/invalid_session')
        assert response.status_code == 404
        data = response.get_json()
        assert 'Session not found' in data['error']

# Integration test
class TestIntegration:
    @patch('app.compliance_agent')
    @patch('app.DocumentProcessor.extract_text_from_pdf')
    def test_full_workflow(self, mock_extract, mock_agent, client):
        """Test complete workflow from upload to download"""
        # Mock text extraction
        mock_extract.return_value = "Sample document content for testing"
        
        # Mock compliance agent
        mock_agent.process_document.return_value = {
            'compliance_report': {
                'overall_score': 80,
                'issues_found': ['Minor grammar issue'],
                'compliant_areas': ['Good structure'],
                'recommendations': ['Fix grammar']
            },
            'corrected_content': "Corrected sample document content for testing",
            'guidelines': ['Use clear sentences'],
            'errors': []
        }
        
        # Upload document
        data = {'file': (io.BytesIO(b'%PDF-1.4 fake pdf'), 'test.pdf')}
        upload_response = client.post('/upload', data=data)
        assert upload_response.status_code == 200
        
        upload_result = upload_response.get_json()
        session_id = upload_result['session_id']
        
        # Download corrected document
        download_response = client.get(f'/download/{session_id}')
        assert download_response.status_code == 200
        assert download_response.headers['Content-Type'] == 'text/plain; charset=utf-8'

# Run tests
if __name__ == '__main__':
    pytest.main(['-v', '--cov=app', 'tests/'])

# conftest.py - pytest configuration
import pytest
import os

def pytest_configure(config):
    """Configure pytest"""
    os.environ.setdefault('AZURE_OPENAI_API_KEY', 'test_key')
    os.environ.setdefault('AZURE_OPENAI_ENDPOINT', 'https://test.openai.azure.com/')
    os.environ.setdefault('AZURE_DEPLOYMENT_NAME', 'gpt-4')

# pytest.ini
[tool:pytest]
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*
addopts = -v --cov=app --cov-report=html --cov-report=term-missing