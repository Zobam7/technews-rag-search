import requests
from bs4 import BeautifulSoup
import json

base_url = "https://techcabal.com/category"
# url = "https://techcabal.com/category/blog/"
load_more_url = "https://techcabal.com/wp-admin/admin-ajax.php"
OUTPUT_FILE = "data/raw_articles.json"
payload = {
"action": "tc3_load_more_posts",
"context": "category",
"posts_per_page":12,
"category_color": "f23204",
}
categories = ['fintech', 'news', 'startups', 'blog', 'consumer-tech']


def nonce_extraction(html):
  soup = BeautifulSoup(html, 'html.parser')
  script = soup.find("script", {"id": "tc-v3-main-js-extra"})
  if not script:
      raise ValueError("Could not find tc-v3-main-js-extra script tag")
  script_text = script.string
  if not script_text:
      raise ValueError("Script tag is empty")
  data = script_text.split('"nonce":"')[1].split('"')[0]
  return data

def get_category_id(html):
  soup = BeautifulSoup(html, 'html.parser')
  button = soup.find("a", {"class": "zkk-load-more-ajax"})
  if not button:
    raise ValueError("Could not find load more button")
  category_id = button['data-category-id']
  return category_id

def get_articles(html, category):
  soup = BeautifulSoup(html, 'html.parser')
  li_tags = soup.find_all("li", {"class": "wp-block-post"})
  if not li_tags:
    raise ValueError("Could not find li tag")
  items = [
    {
      "title": li.h2.string, # type: ignore
      "date": li.time.string, # type: ignore
      "url": li.figure.a.get("href"),# type: ignore
      "category": category
    }
    for li in li_tags
  ]
  return items

def scrape():
  all_articles = []
  for category in categories:
    url = f'{base_url}/{category}'
    response = requests.get(url, timeout=10)
    response.raise_for_status()
    category_articles = get_articles(response.text, category)
    # category_articles.extend(articles)
    print(f"Got first set of articles: {len(category_articles)} articles, total: {len(all_articles)} from: {url}")
    nonce = nonce_extraction(response.text)
    category_id = get_category_id(response.text)
    payload["nonce"] = nonce
    payload["offset"] = 20
    payload["category_id"] = category_id
  
    while len(category_articles) < 50:
      try:
        resp = requests.post(load_more_url, data=payload, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        
        if not data.get('success'):
          print("API not returned success")
          break
        
        html = data['data']['html']
        articles = get_articles(html, category)
        category_articles.extend(articles)
        print(f"Got {len(articles)} articles, total: {len(category_articles)}")
        
        if not data['data']['has_more']:
          print('no more articles to fetch')
          break
        
        payload["offset"] = data['data']['next_offset']
      except Exception as e:
        print('Something went wrong in get more articles: ', str(e))
    all_articles.extend(category_articles)
  
  return all_articles

def main():
  try:    
    articles = scrape()
    print(f"total number of articles found: {len(articles)}")
    with open(OUTPUT_FILE, "w") as f:
      json.dump(articles, f, indent=2)
    return articles
  except Exception as e:
    print('Something went wrong: ', str(e))

main()
