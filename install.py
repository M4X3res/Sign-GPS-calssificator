import subprocess
import sys
import os

def install_requirements():
    req_file = "requirements.txt"
    if os.path.exists(req_file):
        print("File 'requirements.txt' not found.")
        return
    print('⏳ Installing dependencies... ⏳')
    subprocess.check_call([sys.executable, "-m", "pip", "install", "--upgrade", "pip"])
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", req_file])
    print('✅ Dependencies is installed ✅')

if __name__ == "__main__":
    install_requirements()
