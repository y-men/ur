import requests
from typing import Dict, List, Optional
from langchain.agents import tool
from langchain_tavily import TavilyExtract
from tqdm.auto import tqdm
import asyncio
from dotenv import load_dotenv

load_dotenv()

class NASDAQFinancialCrawler:
    def __init__(self):
        self.extractor = TavilyExtract(extract_depth="advanced")
        
    def get_nasdaq_tickers(self) -> List[str]:
        """Get NASDAQ ticker symbols, filtered and clean"""
        try:
            url = 'https://raw.githubusercontent.com/rreichel3/US-Stock-Symbols/main/nasdaq/nasdaq_tickers.json'
            response = requests.get(url)
            tickers = response.json() if response.status_code == 200 else []
            # Simple ETF filter - exclude obvious patterns
            return [t for t in tickers if not any(x in t for x in ['ETF', 'FUND'])]
        except:
            return []
        
    def extract_ticker_data(self, ticker: str) -> Dict:
        """
        TODO: What is the format of data we expect !
        - JSON
            - ticker
            - current_price
            - previous_close
            - daily_change
            - daily_change_percent
            - volume
            - market_cap
        """
        try:
            result = self.extractor.invoke({
                "urls": [f"https://finance.yahoo.com/quote/{ticker}"],
                "format": "text",
                "extract_depth": "advanced"
            })
            return {"ticker": ticker, "data": result}
        except:
            return {"ticker": ticker, "data": None}
        # TODO: Parse the data or call LLM to do it ?

@tool
async def scrape_stock_info(tickers: Optional[List[str]] = None, max_tickers: int = 10):
    """ Scrape NASDAQ stock financial data using Tavily Extract.
    Args:
        tickers: Specific tickers to scrape (if None, gets all NASDAQ)
        max_tickers: Limit number of tickers to process
    """
    crawler = NASDAQFinancialCrawler()
    
    # Get ticker list
    if tickers is None:
        tickers = crawler.get_nasdaq_tickers()[:max_tickers]
    else:
        tickers = tickers[:max_tickers]
    
    # Extract data with progress bar
    results = []
    with tqdm(
        tickers,
        leave=False,
        ascii=' .',
        bar_format='{l_bar}{bar:40}{r_bar}'
    ) as pbar:
        for ticker in pbar:
            result = crawler.extract_ticker_data(ticker)
            results.append(result)

    
    return results

if __name__ == "__main__":
    import pandas as pd
    
    results = asyncio.run(scrape_stock_info.ainvoke({"tickers": ["AAPL", "MSFT"]}))
    for result in results:
        print("======================")
        print(result)
    # df = pd.DataFrame(result)
    # print(df.to_string(index=False))