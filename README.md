# Document Compliance System

An AI-powered system that processes document files (PDF/Word) and checks compliance against English writing guidelines using Flask, LangGraph, and Azure OpenAI.

## Features

- 📄 **Document Processing**: Supports PDF and Word document uploads
- 🤖 **AI-Powered Analysis**: Uses Azure OpenAI GPT-4 for comprehensive compliance checking
- 📋 **Customizable Guidelines**: Default English guidelines with option for custom rules
- 🔧 **Automatic Corrections**: AI-generated corrected versions of non-compliant documents
- 📊 **Detailed Reports**: Comprehensive compliance reports with scores and recommendations
- 🌐 **REST API**: Easy-to-use HTTP endpoints for integration
- ✅ **Testing Suite**: Comprehensive unit and integration tests

## System Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Client App    │───▶│   Flask API      │───▶│  Document       │
│                 │    │                  │    │  Processor      │
└─────────────────┘    └──────────────────┘    └─────────────────┘
                               │                         │
                               ▼                         ▼
                    ┌──────────────────┐    ┌─────────────────┐
                    │  LangGraph       │───▶│  Azure OpenAI   │
                    │  Agent           │    │  GPT-4          │
                    └──────────────────┘    └─────────────────┘
```

## Installation

### Prerequisites

- Python 3.8+
- Azure OpenAI account with GPT-4 deployment
- Virtual environment (recommended)

### Setup Steps

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd document-compliance-system
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**
   ```bash
   cp .env.example .env
   ```
   
   Edit `.env` file:
   ```env
   AZURE_OPENAI_API_KEY=your_azure_openai_api_key_here
   AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
   AZURE_DEPLOYMENT_NAME=gpt-4
   ```

5. **Run the application**
   ```bash
   python app.py
   ```

The API will be available at `http://localhost:5050`

## API Endpoints

### 1. Health Check
- **GET** `/health`
- **Response**: System status and timestamp
- **Example**:
  ```bash
  curl http://localhost:5000/health
  ```

### 2. Upload Document
- **POST** `/upload`
- **Parameters**: 
  - `file` (form-data): PDF or Word document
  - `guidelines` (optional): Custom guidelines (one per line)
- **Response**: Compliance analysis and session ID
- **Example**:
  ```bash
  curl -X POST -F "file=@document.pdf" http://localhost:5000/upload
  ```

### 3. Download Corrected Document
- **GET** `/download/<session_id>`
- **Response**: Corrected document as text file
- **Example**:
  ```bash
  curl -O http://localhost:5000/download/session_123456
  ```

### 4. Get Default Guidelines
- **GET** `/guidelines`
- **Response**: List of default English guidelines
- **Example**:
  ```bash
  curl http://localhost:5000/guidelines
  ```

## Default Guidelines

The system includes these default English writing guidelines:

1. Use clear and concise sentences
2. Avoid passive voice when possible
3. Check grammar and spelling
4. Use proper punctuation
5. Maintain consistent tense
6. Avoid run-on sentences
7. Use appropriate vocabulary
8. Ensure subject-verb agreement

## Usage Examples

### Python Client

```python
import requests

# Upload document
with open('document.pdf', 'rb') as f:
    response = requests.post('http://localhost:5000/upload', 
                           files={'file': f})

result = response.json()
print(f"Compliance Score: {result['compliance_report']['overall_score']}")

# Download corrected version
session_id = result['session_id']
corrected = requests.get(f'http://localhost:5000/download/{session_id}')
with open('corrected_document.txt', 'wb') as f:
    f.write(corrected.content)
```

### Demo Script

Run the included demo script:

```bash
# Basic demo
python client_demo.py

# Interactive mode
python client_demo.py --interactive
```

### Custom Guidelines

```python
import requests

custom_guidelines = [
    "Use active voice exclusively",
    "Keep sentences under 20 words",
    "Use simple vocabulary",
    "Avoid technical jargon"
]

with open('document.pdf', 'rb') as f:
    response = requests.post('http://localhost:5000/upload', 
                           files={'file': f},
                           data={'guidelines': '\n'.join(custom_guidelines)})
```

## Testing

### Run Tests

```bash
# Install test dependencies
pip install pytest pytest-cov

# Run all tests
pytest tests/ -v --cov=app

# Run specific test
pytest tests/test_app.py::TestHealthCheck::test_health_endpoint -v
```

### Test Coverage

```bash
# Generate HTML coverage report
pytest tests/ --cov=app --cov-report=html
# Open htmlcov/index.html in browser
```

## Sample Response

### Compliance Analysis Response

```json
{
  "filename": "sample_document.pdf",
  "analysis_timestamp": "2025-01-15T10:30:00.123456",
  "compliance_report": {
    "overall_score": 75,
    "issues_found": [
      "Inconsistent tense usage throughout document",
      "Several run-on sentences detected",
      "Passive voice used frequently"
    ],
    "compliant_areas": [
      "Good paragraph structure",
      "Appropriate vocabulary usage"
    ],
    "recommendations": [
      "Convert passive voice to active voice",
      "Break long sentences into shorter ones",
      "Maintain consistent present tense"
    ]
  },
  "original_length": 1250,
  "corrected_length": 1180,
  "session_id": "session_abc123",
  "errors": []
}
```

## Error Handling

The system handles various error scenarios:

- **Invalid file types**: Returns 400 error for unsupported formats
- **Large files**: 16MB size limit with appropriate error messages  
- **Processing errors**: Detailed error information in response
- **AI service failures**: Graceful fallbacks and error reporting
- **Session expiration**: Clear error messages for expired sessions

## Performance Considerations

- **File Size**: Optimized for documents up to 16MB
- **Processing Time**: Typical response time 5-15 seconds for standard documents
- **Concurrency**: Flask development server (single-threaded)
- **Production**: Use WSGI server (Gunicorn) for production deployment

## Production Deployment

### Using Gunicorn

```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

### Docker Deployment

```dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 5000

CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "app:app"]
```

## Troubleshooting

### Common Issues

1. **Azure OpenAI Connection Error**
   - Verify API key and endpoint in `.env` file
   - Check Azure OpenAI service status
   - Ensure deployment name is correct

2. **File Processing Error**
   - Check file format (PDF/DOCX supported)
   - Verify file is not corrupted
   - Ensure file size is under 16MB

3. **Import Errors**
   - Activate virtual environment
   - Install all dependencies: `pip install -r requirements.txt`
   - Check Python version (3.8+ required)

### Debug Mode

Enable debug logging:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Ensure all tests pass
6. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For issues and questions:
- Create an issue in the GitHub repository
- Check the troubleshooting section
- Review the test cases for usage examples