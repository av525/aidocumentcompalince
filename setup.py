import subprocess
import sys
import os

def install_requirements():
    """Install requirements with error handling"""
    packages = [
        "flask==2.3.3",
        "werkzeug==2.3.7", 
        "PyPDF2==3.0.1",
        "python-docx==0.8.11",
        "mammoth==1.6.0",
        "requests==2.31.0",
        "python-dotenv==1.0.0"
    ]
    
    print("📦 Installing packages...")
    for package in packages:
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", package])
            print(f"✅ Installed {package}")
        except subprocess.CalledProcessError as e:
            print(f"❌ Failed to install {package}: {e}")
            return False
    
    return True

def create_env_file():
    """Create .env file if it doesn't exist"""
    if not os.path.exists('.env'):
        env_content = """# Azure OpenAI Configuration
AZURE_OPENAI_API_KEY=your_azure_openai_api_key_here
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_DEPLOYMENT_NAME=gpt-4

# Instructions:
# 1. Replace 'your_azure_openai_api_key_here' with your actual API key
# 2. Replace 'your-resource' with your Azure OpenAI resource name
# 3. Update deployment name if different from 'gpt-4'
"""
        with open('.env', 'w') as f:
            f.write(env_content)
        print("✅ Created .env file - please edit it with your credentials")
    else:
        print("ℹ️  .env file already exists")

def main():
    print("🚀 Setting up Document Compliance System...")
    
    # Install packages
    if install_requirements():
        print("✅ All packages installed successfully!")
    else:
        print("❌ Some packages failed to install")
        return
    
    # Create .env file
    create_env_file()
    
    print("\n🎉 Setup complete!")
    print("\nNext steps:")
    print("1. Edit .env file with your Azure OpenAI credentials")
    print("2. Run: python compatible_version.py")
    print("3. Test: curl http://localhost:5000/health")

if __name__ == "__main__":
    main()