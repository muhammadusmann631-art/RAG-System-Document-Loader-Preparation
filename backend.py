from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import requests
import sqlite3
from fastapi.middleware.cors import CORSMiddleware
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import time

# ========== GEMINI API KEY ==========
GEMINI_API_KEY = "AIzaSyCafgmRTjm9Lc6G9GaM-3SoLm2GlnL6Y7E"

app = FastAPI(title="RAG System Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_PATH = "rag_database.db"

# ========== DATABASE SETUP ==========
def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            url TEXT NOT NULL,
            scraped_data TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    conn.commit()
    conn.close()
    print("✅ Database initialized!")

# ========== WEB SCRAPING ==========
def scrape_website(url: str, max_pages: int = 5) -> str:
    """
    Website se content scrape karta hai
    """
    try:
        print(f"🔍 Scraping: {url}")
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        visited = set()
        to_visit = [url]
        all_content = []
        base_domain = urlparse(url).netloc
        
        while to_visit and len(visited) < max_pages:
            current = to_visit.pop(0)
            
            if current in visited:
                continue
                
            try:
                response = requests.get(current, headers=headers, timeout=10)
                
                if response.status_code != 200:
                    continue
                    
                visited.add(current)
                
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Remove unwanted tags
                for tag in soup(['script', 'style', 'nav', 'footer', 'header']):
                    tag.decompose()
                
                # Extract text
                text = soup.get_text(separator=' ', strip=True)
                text = ' '.join(text.split())
                
                if len(text) > 200:
                    all_content.append(f"PAGE: {current}\n{text[:3000]}\n")
                    print(f"✅ Scraped: {len(text)} chars")
                
                # Find more links (only from first page)
                if len(visited) == 1:
                    for link in soup.find_all('a', href=True, limit=10):
                        full_url = urljoin(current, link['href'])
                        parsed = urlparse(full_url)
                        
                        if parsed.netloc == base_domain and full_url not in visited:
                            to_visit.append(full_url)
                
                time.sleep(0.5)
                
            except Exception as e:
                print(f"❌ Error: {e}")
                continue
        
        result = '\n\n'.join(all_content)
        print(f"✅ Total scraped: {len(result)} characters from {len(visited)} pages")
        
        return result if result else "Could not scrape content"
        
    except Exception as e:
        return f"Scraping failed: {str(e)}"

# ========== GEMINI AI CALL ==========
def call_gemini(prompt: str) -> str:
    """
    Gemini API ko call karta hai
    """
    try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={GEMINI_API_KEY}"
        
        headers = {"Content-Type": "application/json"}
        payload = {
            "contents": [{"parts": [{"text": prompt}]}]
        }
        
        response = requests.post(url, headers=headers, json=payload, timeout=30)
        
        if response.status_code == 200:
            data = response.json()
            answer = data.get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "")
            return answer.strip() if answer else "Sorry, no answer available"
        else:
            return f"API Error: {response.status_code}"
            
    except Exception as e:
        return f"Error: {str(e)}"

# ========== DATABASE FUNCTIONS ==========
def save_company(name: str, url: str, data: str):
    """Company data save karta hai"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT OR REPLACE INTO companies (name, url, scraped_data)
        VALUES (?, ?, ?)
    """, (name, url, data))
    conn.commit()
    conn.close()

def get_company(name: str):
    """Company data retrieve karta hai"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT url, scraped_data FROM companies WHERE name = ?", (name,))
    result = cursor.fetchone()
    conn.close()
    return result

def get_all_companies():
    """All companies list karta hai"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT name, url, created_at FROM companies ORDER BY created_at DESC")
    companies = cursor.fetchall()
    conn.close()
    return companies

# ========== PYDANTIC MODELS ==========
class CompanyRequest(BaseModel):
    name: str
    url: str

class ChatRequest(BaseModel):
    company_name: str
    question: str

# ========== API ROUTES ==========
@app.get("/")
def root():
    return {"message": "USMANNNNNNNNNNNNNNNNNNN RAG System Backend Running!"}

@app.post("/api/add_company")
async def add_company(req: CompanyRequest):
    """
    Company add karta hai aur scrape karta hai
    """
    try:
        if not req.url.startswith(('http://', 'https://')):
            raise HTTPException(status_code=400, detail="URL must start with http:// or https://")
        
        print(f"📝 Adding company: {req.name}")
        
        # Scrape website
        scraped_data = scrape_website(req.url)
        
        if len(scraped_data) < 100:
            return {
                "status": "warning",
                "message": f"⚠ Limited content scraped from {req.name}",
                "content_length": len(scraped_data)
            }
        
        # Save to database
        save_company(req.name, req.url, scraped_data)
        
        return {
            "status": "success",
            "message": f"✅ {req.name} successfully added!",
            "content_length": len(scraped_data)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/companies")
async def get_companies():
    """
    All companies ki list return karta hai
    """
    companies = get_all_companies()
    result = []
    for c in companies:
        result.append({
            "name": c[0],
            "url": c[1],
            "created_at": c[2]
        })
    return {"companies": result}

@app.post("/api/chat")
async def chat(req: ChatRequest):
    """
    RAG-based chat - Company data se answer deta hai
    """
    try:
        # Get company data
        company_data = get_company(req.company_name)
        
        if not company_data:
            return {"answer": f"❌ {req.company_name} ka data nahi mila. Pehle company add karein!"}
        
        scraped_content = company_data[1]
        
        # Create RAG prompt
        prompt = f"""
You are a helpful AI assistant that answers questions ONLY based on the provided company data.

COMPANY DATA:
{scraped_content}

USER QUESTION: {req.question}

INSTRUCTIONS:
1. Answer ONLY using information from the company data above
2. If the answer is not in the data, say: "Is baare mein company data mein information nahi hai"
3. Be concise and helpful
4. Use Roman Urdu if question is in Roman Urdu, otherwise use English
5. DO NOT use any external knowledge

ANSWER:"""

        # Call Gemini AI
        answer = call_gemini(prompt)
        
        return {"answer": answer}
        
    except Exception as e:
        return {"answer": f"❌ Error: {str(e)}"}

@app.delete("/api/delete_company/{company_name}")
async def delete_company(company_name: str):
    """Company delete karta hai"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM companies WHERE name = ?", (company_name,))
        conn.commit()
        conn.close()
        return {"status": "success", "message": f"✅ {company_name} deleted!"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Initialize database
init_db()
print("🚀 RAG System Backend Ready!")
print("📍 Running on: http://127.0.0.1:8000")