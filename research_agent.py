from __future__ import annotations
import asyncio
from typing import List, Optional
from dataclasses import dataclass

from pydantic import BaseModel, Field
from pydantic_ai import Agent, RunContext
from ddgs import DDGS
import httpx
from bs4 import BeautifulSoup
from dotenv import load_dotenv

load_dotenv()

# --- Data Models ---

class ClassificationResult(BaseModel):
    is_ticker: bool
    subject: str = Field(description="The main subject (e.g., 'NVIDIA Corporation' or 'Quantum Computing')")
    context: str = Field(description="Industry or topic context")

class ResearchAngle(BaseModel):
    title: str = Field(description="Title of the research angle (e.g. 'SWOT Analysis', 'Recent Financial Performance')")
    keywords: List[str] = Field(description="List of keywords to search for this angle")
    description: str = Field(description="Short description of what to look for")

class ResearchSection(BaseModel):
    title: str
    content: str
    sources: List[str] = Field(description="List of source URLs used")

class ResearchReport(BaseModel):
    executive_summary: str
    sections: List[ResearchSection]
    risks_uncertainties: str
    what_to_watch_next: List[str]

# --- Dependencies ---

@dataclass
class ResearchDeps:
    client: httpx.AsyncClient

# --- Tools ---

async def search_tool(query: str, max_results: int = 5) -> List[dict]:
    """
    Search DuckDuckGo for the given query.
    Returns a list of dictionaries with 'title', 'href', 'body'.
    """
    print(f"Executing search for: {query}")
    results = []
    try:
        # DDGS is synchronous but fast enough for this prototype, or we could run in executor
        # Using DDGS as a context manager is recommended
        with DDGS() as ddgs:
            # text() returns an iterator
            for r in ddgs.text(query, max_results=max_results):
                results.append(r)
    except Exception as e:
        print(f"Search error: {e}")
    return results

async def fetch_page_tool(ctx: RunContext[ResearchDeps], url: str) -> str:
    """
    Fetch the content of a URL and return a simplified text representation.
    """
    print(f"Fetching URL: {url}")
    try:
        response = await ctx.deps.client.get(url, follow_redirects=True, timeout=10.0)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Remove script and style elements
        for script in soup(["script", "style"]):
            script.decompose()
            
        text = soup.get_text()
        
        # Break into lines and remove leading/trailing space on each
        lines = (line.strip() for line in text.splitlines())
        # Break multi-headlines into a line each
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        # Drop blank lines
        text = '\n'.join(chunk for chunk in chunks if chunk)
        
        # Limit content length to avoid overflowing context
        return text[:10000] 
    except Exception as e:
        return f"Error fetching {url}: {e}"


#   --- Agents --- 

# 1. Classification Agent
classify_agent = Agent(
    'openrouter:google/gemini-2.5-flash-lite-preview-09-2025',
    system_prompt ='You are a classifier. Determine if the user input is a specific stock ticker (like NVDA, AAPL, TSLA) or a general research query. '
                  'If it is a ticker, return the company name and industry context. '
                  'If it is a general query, clarify the main topic.',
    output_type=ClassificationResult
)

# 2. Planning Agent
plan_agent = Agent(
    'openrouter:google/gemini-2.5-flash-lite-preview-09-2025',
    system_prompt='You are a research planner. Given a topic and initial search context, generate 3-4 distinct research angles (keywords) to investigate. '
                  'Ensure they are non-overlapping and cover key aspects (SWOT, Financials, Competitors, etc. for stocks; Key trends, History, Pros/Cons for general topics).',
    output_type=List[ResearchAngle]
)

async def deep_research(user_input :str):

    classify_Result =  await classify_agent.run(
        f"Classify this input :  '{user_input}'"
    )
    Classification = classify_Result.output
    types = Classification.is_ticker
    subject = Classification.subject
    context = Classification.context

    print(Classification)
    print(types)
    print(subject)
    print(context)

    # Step 2: Initial Discovery
    # yield "ðŸŒ Performing initial discovery search..."
    initial_search_results = await search_tool(f"{subject} {context} overview", max_results=3)
    initial_context = "\n".join([f"- {r['title']}: {r['body']}" for r in initial_search_results])

    print(initial_context)
    
    # Step 3: Planning
    # yield "ðŸ“‹ Planning research strategy..."
    plan_res = await plan_agent.run(
        f"Topic: {subject}\nContext: {context}\nInitial Search Context:\n{initial_context}"
    )
    angles = plan_res.output

    print(angles)


if __name__ == "__main__":
    user_input = "give me deep research on Iran vs Israel war"
    asyncio.run(deep_research(user_input))
