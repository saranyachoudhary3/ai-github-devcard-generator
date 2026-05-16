from mcp.server.fastmcp import FastMCP
import httpx
import os
import json
from google import genai
from typing import Dict, List
from dotenv import load_dotenv

load_dotenv()

# Initialize FastMCP server
mcp = FastMCP("GitHubDevCardTools")

# Initialize Gemini client
client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))

@mcp.tool()
async def scrape_github(username: str) -> dict:
    """Fetch GitHub statistics for a given username."""
    async with httpx.AsyncClient() as client:
        # Fetch profile info
        profile_res = await client.get(f"https://api.github.com/users/{username}")
        if profile_res.status_code != 200:
            return {"error": f"User {username} not found"}
        
        profile = profile_res.json()
        
        # Fetch repos
        repos_res = await client.get(f"https://api.github.com/users/{username}/repos?sort=updated&per_page=30")
        repos = repos_res.json() if repos_res.status_code == 200 else []
        
        # Process repos: sort by stars and pick top 6
        sorted_repos = sorted(repos, key=lambda x: x.get("stargazers_count", 0), reverse=True)[:6]
        
        top_repos = []
        languages = {}
        for r in sorted_repos:
            lang = r.get("language")
            if lang:
                languages[lang] = languages.get(lang, 0) + 1
            
            top_repos.append({
                "name": r.get("name"),
                "stars": r.get("stargazers_count"),
                "language": lang,
                "description": r.get("description")
            })
            
        return {
            "name": profile.get("name") or username,
            "bio": profile.get("bio"),
            "location": profile.get("location"),
            "public_repos": profile.get("public_repos"),
            "followers": profile.get("followers"),
            "avatar_url": profile.get("avatar_url"),
            "top_repos": top_repos,
            "languages": languages
        }

@mcp.tool()
async def analyze_profile(github_data: dict) -> dict:
    """Analyze profile data using Gemini to determine vibe and theme."""
    prompt = f"""
    Analyze this GitHub profile data and return a JSON object.
    Data: {json.dumps(github_data)}
    
    Return exactly this JSON structure:
    {{
        "developer_vibe": "one sentence personality summary",
        "top_skills": ["skill1", "skill2", "skill3"],
        "fun_fact": "clever inference from repos",
        "card_theme": "one of: hacker, builder, researcher, designer, open-source-hero"
    }}
    """
    
    response = client.models.generate_content(
        model="gemini-flash-latest",
        contents=prompt,
        config={
            "response_mime_type": "application/json"
        }
    )
    
    return json.loads(response.text)

@mcp.tool()
async def generate_card_html(username: str, github_data: dict, analysis: dict) -> str:
    """Generate a beautiful self-contained HTML dev card."""
    theme = analysis.get("card_theme", "builder")
    
    # Simple theme mapping
    themes = {
        "hacker": {"bg": "#0d1117", "text": "#58a6ff", "accent": "#238636"},
        "builder": {"bg": "#ffffff", "text": "#24292f", "accent": "#0969da"},
        "researcher": {"bg": "#f6f8fa", "text": "#1f2328", "accent": "#8250df"},
        "designer": {"bg": "#fff8f2", "text": "#3b2314", "accent": "#d44317"},
        "open-source-hero": {"bg": "#f0f9ff", "text": "#0c4a6e", "accent": "#0ea5e9"}
    }
    
    style = themes.get(theme, themes["builder"])
    
    skills_html = "".join([f'<span class="badge">{s}</span>' for s in analysis.get("top_skills", [])])
    repos_html = "".join([
        f'<div class="repo"><strong>{r["name"]}</strong> ★{r["stars"]} - {r["language"]}</div>'
        for r in github_data.get("top_repos", [])[:3]
    ])

    html = f"""
    <div id="dev-card" style="background: {style['bg']}; color: {style['text']}; border: 2px solid {style['accent']}; padding: 20px; border-radius: 12px; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif; max-width: 400px; box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1);">
        <div style="display: flex; align-items: center; gap: 15px; margin-bottom: 15px;">
            <img src="{github_data.get('avatar_url')}" style="width: 80px; height: 80px; border-radius: 50%; border: 3px solid {style['accent']};">
            <div>
                <h2 style="margin: 0;">{github_data.get('name')}</h2>
                <p style="margin: 0; font-style: italic; opacity: 0.8;">@{username}</p>
            </div>
        </div>
        <p><strong>Vibe:</strong> {analysis.get('developer_vibe')}</p>
        <div style="margin: 10px 0;">{skills_html}</div>
        <div style="display: flex; justify-content: space-between; font-size: 0.9em; margin: 15px 0; border-top: 1px solid #ddd; padding-top: 10px;">
            <span>📦 {github_data.get('public_repos')} Repos</span>
            <span>👥 {github_data.get('followers')} Followers</span>
        </div>
        <div style="font-size: 0.85em;">
            <h4 style="margin: 0 0 5px 0;">Top Repos</h4>
            {repos_html}
        </div>
        <p style="font-size: 0.8em; margin-top: 15px; text-align: right; color: {style['accent']};">✨ {analysis.get('fun_fact')}</p>
        <style>
            .badge {{ background: {style['accent']}; color: white; padding: 2px 8px; border-radius: 10px; font-size: 0.75em; margin-right: 5px; }}
            .repo {{ margin-bottom: 4px; padding: 4px; background: rgba(0,0,0,0.05); border-radius: 4px; }}
        </style>
    </div>
    """
    return html

@mcp.tool()
async def save_card(username: str, html: str) -> str:
    """Save the HTML to static/cards/{username}.html."""
    # Use absolute path relative to this file
    base_dir = os.path.dirname(os.path.abspath(__file__))
    dir_path = os.path.join(base_dir, "static", "cards")
    
    if not os.path.exists(dir_path):
        os.makedirs(dir_path, exist_ok=True)
        
    file_path = os.path.join(dir_path, f"{username}.html")
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(html)
        
    return f"/static/cards/{username}.html"

if __name__ == "__main__":
    mcp.run()
