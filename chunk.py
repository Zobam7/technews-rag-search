import json
import requests
from bs4 import BeautifulSoup
disk_articles_path = "data/raw_articles.json"
OUTPUT_FILE = "data/chunks.jsonl"

def load_articles_from_disk():
  try:
    with open(disk_articles_path, 'r') as f:
      articles = json.loads(f.read())
      return articles
  except Exception as e:
    raise e

def parse_and_chunk_article(html, article):
  chunks = []
  soup = BeautifulSoup(html, 'html.parser')
  body = soup.find('div', {"class": "wp-block-post-content"})
  if not body:
    raise ValueError("Article content not found")
  
  p_tags = body.find_all("p")
  if not p_tags:
    raise ValueError("No p tags found")
  
  for p in p_tags:
    if isinstance(p.text, str) and len(p.text) > 50:
      chunk = {
        "content": p.text,
        "url": article['url'],
        "title": article['title'],
        "date": article['date'],
        "category": article['category']
      }
      chunks.append(chunk)
  
  return chunks


def get_visited_urls():
  parsed_data = []
  visited_urls = set()
  try:
    with open(OUTPUT_FILE, 'r') as file:
      for line in file:
        clean_line = line.strip()
        if clean_line:
          item = json.loads(clean_line)
          parsed_data.append(item)
    for data in parsed_data:
      visited_urls.add(data['url'])
      
    return visited_urls
  except FileNotFoundError:
    return set()
  except Exception as e:
    print("Error in reading output file")
    raise e

def create_chunks(articles):
  visited_articles = get_visited_urls()
  for article in articles:
    if article["url"] in visited_articles:
      continue
    try:
      response = requests.get(article["url"], timeout=10)
      response.raise_for_status()
      chunks = parse_and_chunk_article(response.text, article)
      print(f"Gotten {len(chunks)} chunks, about to start writting to file")
      if len(chunks) > 0:
        try:
          with open(OUTPUT_FILE, 'a') as file:
            for chunk in chunks:
              file.write(json.dumps(chunk) + "\n")
          visited_articles.add(article['url'])          
          print(f"done writting to file")
        except Exception as e:
          raise e
        
    except Exception as e:
      raise e

def main():
  try:
    articles = load_articles_from_disk()
    create_chunks(articles)
  except Exception as e:
    print(str(e))
    
main()