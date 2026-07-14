import argparse
import random
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import pandas as pd
import requests
from bs4 import BeautifulSoup
from tqdm import tqdm

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "th-TH,th;q=0.9,en-US;q=0.8,en;q=0.7",
    "Referer": "https://www.kaohoon.com/",
}


def _norm(s: str) -> str:
    return s.lower().replace(" ", "").replace(" ", "")


def has_keyword(keywords, text):
    t = _norm(text)
    return isinstance(keywords, list) and any(t in _norm(str(kw)) for kw in keywords)


def fetch_news_content(news_url, session):
    try:
        news_response = session.get(news_url, timeout=10)
        news_soup = BeautifulSoup(news_response.text, "html.parser")

        content_div = news_soup.find('div', class_='entry-content entry clearfix')
        tag_div = news_soup.find('div', class_='post-bottom-meta post-bottom-tags post-tags-classic')

        news_text = None
        if content_div:
            paragraphs = content_div.find_all('p')
            news_text = ' '.join(p.get_text(strip=True) for p in paragraphs)

        keywords = []
        keyurls = []
        if tag_div:
            tag_span = tag_div.find('span', class_='tagcloud')
            if tag_span:
                tags = tag_span.find_all('a')
                keywords = [a.get_text(strip=True) for a in tags]
                keyurls = [a.get('href') for a in tags]

        return {'url': news_url, 'content': news_text, 'keywords': keywords, 'keyurls': keyurls}

    except Exception:
        return {'url': news_url, 'content': None, 'keywords': [], 'keyurls': []}


def call_news(lag_day):
    """Get data"""
    kaohoon_news = pd.DataFrame()
    session = requests.Session()
    session.headers.update(HEADERS)

    for num_page in tqdm(range(1, lag_day)):
        url = f"https://www.kaohoon.com/latest-news/page/{num_page}"
        response = session.get(url, timeout=15)
        soup = BeautifulSoup(response.text, "html.parser")
        html_tag1 = soup.find_all('div', class_='tie-col-md-1 tie-col-sm-2 tie-col-xs-2')
        html_tag2 = soup.find_all('div', class_='tie-col-md-11 tie-col-sm-10 tie-col-xs-10')

        href_list, text_list, date_list, time_list = [], [], [], []

        for tag in range(len(html_tag1)):
            time_tag = html_tag1[tag].find('div', style="color: #fc0309; font-size: 15px;")
            date_tag = html_tag1[tag].find('div', style="font-size: 11px;")
            if html_tag1:
                time_list.append(time_tag.text)
                date_list.append(date_tag.text)

        news_urls = []
        for tag in range(len(html_tag2)):
            ref_tag = html_tag2[tag].find('a')
            text_tag = html_tag2[tag].find('h5')
            if text_tag:
                href_list.append(ref_tag.get('href'))
                text_list.append(text_tag.text)
                news_urls.append(ref_tag.get('href'))

        results = {}
        with ThreadPoolExecutor(max_workers=5) as executor:
            futures = {executor.submit(fetch_news_content, u, session): u for u in news_urls}
            for future in as_completed(futures):
                result = future.result()
                results[result['url']] = result

        content_list = [results[u]['content'] for u in href_list]
        keyword_list = [results[u]['keywords'] for u in href_list]
        keyurl_list = [results[u]['keyurls'] for u in href_list]

        data = {
            'date': date_list,
            'time': time_list,
            'link_news': href_list,
            'headline_news': text_list,
            'content_news': content_list,
            'keyword': keyword_list,
            'keyurl': keyurl_list
        }

        df = pd.DataFrame(data)
        kaohoon_news = pd.concat([kaohoon_news, df], axis=0).reset_index(drop=True)
        kaohoon_news['source'] = 'Kaohoon'

        time.sleep(random.uniform(1, 3))

    cols = ["date", "time"]
    kaohoon_news[cols] = kaohoon_news[cols].apply(lambda x: x.str.strip())

    return kaohoon_news


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--pages", type=int, default=20, help="Number of pages to scrape (lag_day)")
    parser.add_argument("--out", type=str, default="kaohoon_news.csv", help="Output CSV path")
    args = parser.parse_args()

    start_time = time.perf_counter()
    result = call_news(args.pages)
    result.to_csv(args.out, index=False, encoding="utf-8-sig")
    end_time = time.perf_counter()

    print(f"Scraped {len(result)} rows in {end_time - start_time:.1f}s -> {args.out}")
