import asyncio
from playwright.async_api import async_playwright
import json

START_URL = "https://chainwitcher.com/author/sarah-abbas/"
OUTPUT_FILE = "all_blog_links.json"

async def main():
    all_links = []
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        page_num = 1
        while page_num <= 19:
            if page_num == 1:
                url = START_URL
            else:
                url = f"https://chainwitcher.com/author/sarah-abbas/page/{page_num}/"
            await page.goto(url)
            links = await page.eval_on_selector_all(
                "h3.entry-title.td-module-title a",
                "els => els.map(e => e.href)"
            )
            print(f"Page {page_num}: Found {len(links)} articles.")
            if not links:
                break
            all_links.extend(links)
            page_num += 1
        await browser.close()
    # Remove duplicates
    all_links = list(dict.fromkeys(all_links))
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(all_links, f, ensure_ascii=False, indent=2)
    print(f"Total unique articles found: {len(all_links)}. Saved to {OUTPUT_FILE}.")

if __name__ == "__main__":
    asyncio.run(main())
