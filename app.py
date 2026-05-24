import os
import requests
import re
import time
import threading
from flask import Flask

# ==========================================
# DIGITAL BLOODHOUND - OSINT SECRET SCANNER
# Written by: cook45
# Target: GitHub Public Event Stream
# Environment: Render.com (Flask Web App Mode)
# ==========================================

app = Flask(__name__)

# Ganti dengan GitHub Personal Access Token kamu agar limit rate lebih tinggi
GITHUB_TOKEN = "" 

HEADERS = {
    "Accept": "application/vnd.github.v3+json"
}
if GITHUB_TOKEN:
    HEADERS["Authorization"] = f"token {GITHUB_TOKEN}"

# Daftar Regex untuk memburu Harta Karun
REGEX_PATTERNS = {
    "EVM_Private_Key_Context": r"(?i)(?:private[_-]?key|secret|pkey)[\s:=]+['\"]?(?:0x)?([0-9a-f]{64})['\"]?",
    "EVM_Private_Key_Raw": r"(?:0x)?[0-9a-fA-F]{64}",
    "AWS_Access_Key": r"AKIA[0-9A-Z]{16}",
    "AWS_Secret_Key": r"(?i)aws_secret_access_key[\s:=]+['\"]?([A-Za-z0-9/+=]{40})['\"]?",
    "OpenAI_API_Key": r"sk-[a-zA-Z0-9]{48}",
    "Discord_Bot_Token": r"M[A-Za-z0-9_-]{23,25}\.[A-Za-z0-9_-]{6}\.[A-Za-z0-9_-]{27}",
    "Mnemonic_Phrase": r"(?i)mnemonic[\s:=]+['\"]?([a-z ]{10,})['\"]?"
}

def scan_patch_for_secrets(patch_text, repo_name, commit_url):
    found_something = False
    for name, pattern in REGEX_PATTERNS.items():
        matches = re.findall(pattern, patch_text)
        for match in matches:
            secret = match if isinstance(match, str) else match[0]
            if name == "EVM_Private_Key_Raw" and not any(keyword in patch_text.lower() for keyword in ['key', 'secret', 'wallet', 'account']):
                continue
                
            print(f"\n[!!!] BINGO: {name} DITEMUKAN!")
            with open("bloodhound_loot.log", "a") as f:
                f.write(f"[{name}] | {repo_name} | {secret} | {commit_url}\n")
            found_something = True
    return found_something

def get_latest_commits():
    try:
        res = requests.get("https://api.github.com/events", headers=HEADERS)
        if res.status_code == 200:
            events = res.json()
            for event in events:
                if event['type'] == 'PushEvent':
                    repo_name = event['repo']['name']
                    commits = event['payload'].get('commits', [])
                    for commit in commits:
                        commit_url = commit['url']
                        html_url = f"https://github.com/{repo_name}/commit/{commit['sha']}"
                        commit_res = requests.get(commit_url, headers=HEADERS)
                        if commit_res.status_code == 200:
                            commit_data = commit_res.json()
                            if 'files' in commit_data:
                                for file in commit_data['files']:
                                    if 'patch' in file:
                                        scan_patch_for_secrets(file['patch'], repo_name, html_url)
                        time.sleep(0.5)
    except Exception as e:
        print(f"[x] Error saat mengendus: {e}")

# Fungsi ini yang akan berjalan abadi di latar belakang (Background Thread)
def hunt_forever():
    print("[*] Anjing Pelacak dilepas ke alam liar GitHub...")
    while True:
        get_latest_commits()
        time.sleep(30)

# Render.com Butuh Web Server (Flask) agar Portnya terbuka
@app.route('/')
def home():
    try:
        with open("bloodhound_loot.log", "r") as f:
            loot = f.readlines()
            loot_html = "<br>".join(loot[-20:]) # Tampilkan 20 tangkapan terakhir
    except:
        loot_html = "Belum ada hasil tangkapan..."
        
    return f"""
    <html>
        <head>
            <title>Bloodhound Dashboard</title>
            <style>body{{background-color:black; color:#00ff00; font-family:monospace; padding:20px;}}</style>
        </head>
        <body>
            <h1>🩸 DIGITAL BLOODHOUND IS ACTIVE 🩸</h1>
            <p>Radar beroperasi 24/7 memindai GitHub Public Stream.</p>
            <hr>
            <h3>Tangkapan Terbaru:</h3>
            <p>{loot_html}</p>
        </body>
    </html>
    """

if __name__ == '__main__':
    # 1. Jalankan Radar di dimensi terpisah (Thread) agar tidak nge-hang
    hunter_thread = threading.Thread(target=hunt_forever, daemon=True)
    hunter_thread.start()
    
    # 2. Buka pintu Web Server untuk Render.com
    port = int(os.environ.get("PORT", 10000))
    app.run(host='0.0.0.0', port=port)
