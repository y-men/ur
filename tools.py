
from langchain.agents import tool
from logger import logger
from langchain_tavily import TavilyCrawl, TavilyExtract, TavilyMap
import asyncio

@tool
def scrape_stock_info():
    """
    Scrape stock information from various sources.
    """
    logger.info("Scraping stock information...")
    tavily_extract = TavilyExtract()
    tavily_map = TavilyMap(max_depth=5, max_breadth=20, max_pages=1000)
    tavily_crawl = TavilyCrawl()
    
    


if __name__ == "__main__":
    asyncio.run(scrape_stock_info())