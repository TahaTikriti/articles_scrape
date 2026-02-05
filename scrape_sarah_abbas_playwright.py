import asyncio
from playwright.async_api import async_playwright
import os
import json
from bs4 import BeautifulSoup

ARTICLES_DIR = "sarah_abbas_articles"
LINKS_FILE = "all_blog_links.json"
ARTICLES_PER_PAGE = 8  # Adjust if the number of articles per page is different

def clean_filename(s):
    return "".join(c if c.isalnum() or c in (" ", "_", "-") else "_" for c in s).strip()

def html_to_markdown(soup):
    md = []
    for el in soup.children:
        if el.name == 'h1':
            md.append(f"# {el.get_text(strip=True)}\n")
        elif el.name == 'h2':
            md.append(f"## {el.get_text(strip=True)}\n")
        elif el.name == 'h3':
            md.append(f"### {el.get_text(strip=True)}\n")
        elif el.name == 'p':
            text = el.get_text(strip=True)
            if text:
                md.append(f"{text}\n")
        elif el.name == 'ul':
            for li in el.find_all('li', recursive=False):
                md.append(f"- {li.get_text(strip=True)}")
            md.append("")
        elif el.name == 'ol':
            for i, li in enumerate(el.find_all('li', recursive=False), 1):
                md.append(f"{i}. {li.get_text(strip=True)}")
            md.append("")
        elif el.name == 'img':
            alt = el.get('alt', '')
            src = el.get('src', '')
            if src:
                md.append(f"![{alt}]({src})\n")
        elif el.name:
            # Recursively process children for other tags
            md.append(html_to_markdown(el))
        elif isinstance(el, str):
            text = el.strip()
            if text:
                md.append(text)
    return "\n".join(md)

async def extract_article_data(page, url):
    await page.goto(url)
    await page.wait_for_selector("h1.tdb-title-text")
    title = await page.text_content("h1.tdb-title-text")
    date = await page.get_attribute("time.entry-date", "datetime")
    author = await page.text_content(".tdb-author-name")
    # Main image
    img = await page.get_attribute(".tdb_single_featured_image img", "src")
    img_alt = await page.get_attribute(".tdb_single_featured_image img", "alt") or "Main Image"
    # Article content (HTML)
    content_html = await page.inner_html(".tdb_single_content .tdb-block-inner")
    soup = BeautifulSoup(content_html, "html.parser")
    content_md = html_to_markdown(soup)
    return {
        "url": url,
        "title": title.strip() if title else "",
        "date": date,
        "author": author.strip() if author else "",
        "main_image": img,
        "main_image_alt": img_alt,
        "content_md": content_md
    }

async def main():
    os.makedirs(ARTICLES_DIR, exist_ok=True)
    with open(LINKS_FILE, "r", encoding="utf-8") as f:
        all_links = json.load(f)
    error_log_path = os.path.join(ARTICLES_DIR, "error_log.txt")
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()
        
        # Injecting the fake cursor script
        await page.add_init_script("""
            const cursor = document.createElement('div');
            cursor.style.width = '10px';
            cursor.style.height = '10px';
            cursor.style.background = 'red';
            cursor.style.borderRadius = '50%';
            cursor.style.position = 'fixed';
            cursor.style.zIndex = '9999';
            cursor.style.pointerEvents = 'none';
            document.body.appendChild(cursor);
            document.addEventListener('mousemove', e => {
                cursor.style.left = e.clientX + 'px';
                cursor.style.top = e.clientY + 'px';
            });
        """)
        
        for idx, link in enumerate(all_links):
            page_num = idx // ARTICLES_PER_PAGE + 1
            page_dir = os.path.join(ARTICLES_DIR, f"page_{page_num}")
            os.makedirs(page_dir, exist_ok=True)
            print(f"Scraping: {link}")
            try:
                article_data = await extract_article_data(page, link)
                fname = clean_filename(article_data['title'][:50]) or f"article_{idx+1}"
                file_path = os.path.join(page_dir, f"{fname}.md")
                with open(file_path, "w", encoding="utf-8") as f:
                    f.write(f"# {article_data['title']}\n\n")
                    f.write(f"**Date:** {article_data['date']}  \n")
                    f.write(f"**Author:** {article_data['author']}  \n")
                    f.write(f"**URL:** {article_data['url']}  \n")
                    if article_data['main_image']:
                        f.write(f"![{article_data['main_image_alt']}]({article_data['main_image']})\n\n")
                    f.write(article_data['content_md'])
            except Exception as e:
                print(f"Error scraping {link}: {e}")
                with open(error_log_path, "a", encoding="utf-8") as err_f:
                    err_f.write(f"{link} - {e}\n")
            await asyncio.sleep(1)  # Short delay to avoid rate-limiting
        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
