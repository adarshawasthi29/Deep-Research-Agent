from typing import Type
from ddgs import DDGS
import httpx
from bs4 import BeautifulSoup

def search_tool(query:str, max_results:int=2):
    result = []
    try:
        with DDGS() as ddgs:
            for r in ddgs.text(query,max_results=max_results):
                result.append(r)
    except Exception as e:
        print(f"Error searching: {e}")
    
    return result

def fetch_page(url:str, max_chars:int=5000):
    try:
        resp = httpx.get(url,follow_redirects=True)
    except Exception as e:
        print(f"Error fetching page: {e}")
        return None
    return resp.text

def extract_text(html_content:str):

    #  It build an html tree in memory from html string
    soup = BeautifulSoup(html_content, "html.parser")

    # remove noice, scripts and styles
    for tag in soup(["script", "style", "nav","footer","aside"]):
        tag.decompose()
    
    #  Now collecting all the text info of the page
    text = soup.get_text()

    #  Arranging the text in easy to read format
    #  Breaking whole text into lines , then smaller phrases or chunks inside each line
    lines = (line.strip() for line in text.splitlines())
    print("type of lines",type(lines))
    chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
    print("type of chunks ",type(chunks))
    cleaned_text = "\n".join(chunk for chunk in chunks if chunk)
    print("type of cleaned_text ",type(cleaned_text))
    print(cleaned_text[:10000])
    return cleaned_text[:10000]


    

def main():
    query = "what is the latest news related to Indian oil tanker released from strait of hormus ?"
    result = search_tool(query)
    print("result type",{type(result)})
    cnt = 1
    for i in result:
        print(f"{cnt}th result ", i)
        print()
        print()
        text = fetch_page(i["href"])
        cleaned_text = extract_text(text)
        print(f"{cnt}th result text ", cleaned_text)
        cnt+=1

if __name__ == "__main__":
    main()