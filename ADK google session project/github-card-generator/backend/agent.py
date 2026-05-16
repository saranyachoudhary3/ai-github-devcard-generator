import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

# Import the tools directly
from mcp_server import scrape_github, analyze_profile, generate_card_html, save_card

# Load environment variables
load_dotenv()

# Initialize the Gemini client
client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))

async def run_agent(username: str):
    """
    Manually orchestrate the tools in sequence because the current SDK 
    version does not support automatic calling of async coroutines.
    """
    print(f"--- Starting generation for: {username} ---")
    
    try:
        # 1. Scrape
        print("Step 1: Scraping GitHub...")
        github_data = await scrape_github(username)
        if "error" in github_data:
            return f"Error: {github_data['error']}"
        
        # 2. Analyze
        print("Step 2: Analyzing Profile...")
        analysis = await analyze_profile(github_data)
        
        # 3. Generate HTML
        print("Step 3: Generating HTML Card...")
        html_content = await generate_card_html(username, github_data, analysis)
        
        # 4. Save
        print("Step 4: Saving Card...")
        relative_url = await save_card(username, html_content)
        
        print(f"--- Success! Card saved to {relative_url} ---")
        return f"Dev card successfully generated for {username}."
        
    except Exception as e:
        print(f"Agent Error: {str(e)}")
        raise e
