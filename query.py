import pickle
from models import generate_embedding, Retriever
from index import generate_document_embeddings

BM25_PATH = 'data/bm25_index.pkl'
VECTOR_PATH = 'data/vector_index.pkl'

from dotenv import load_dotenv
from anthropic import Anthropic

load_dotenv()

client = Anthropic()
model = "claude-haiku-4-5"

# Helper functions
from anthropic.types import Message
def add_user_message(messages, message):
    user_message = {
        "role": "user", 
        "content": message.content if isinstance(message, Message) else message
    }
    messages.append(user_message)


def add_assistant_message(messages, message):
    assistant_message = {"role": "assistant", "content": message.content if isinstance(message, Message) else message}
    messages.append(assistant_message)


def chat(messages, system=None, temperature=1.0, stop_sequences=[], tools=None):
    params = {
        "model": model,
        "max_tokens": 1000,
        "messages": messages,
        "temperature": temperature,
        "stop_sequences": stop_sequences,
    }
    
    if tools:
        params['tools'] = tools

    if system:
        params["system"] = system

    message = client.messages.create(**params)
    return message

def text_from_message(message):
    return "\n".join(
        [block.text for block in message.content if block.type == "text"]
    )

def load_from_disk(path: str):
  try:
    with open(path, 'rb') as file:
      data = pickle.load(file)
    return data
  except FileNotFoundError:
    raise
  except Exception as e:
    raise


def main():
  messages = []
  bm25_index_data = load_from_disk(BM25_PATH)
  vector_index_data = load_from_disk(VECTOR_PATH)
  vector_index_data._embedding_fn = generate_embedding
  retriever = Retriever(bm25_index_data, vector_index_data)
  while True:
    query = input("Enter your question: ").strip()
    if not query:
      print("Please enter a valid question.")
      return
    try:
      results = retriever.search(query, 3)
      for doc, score in results:
        print(score, "\n", doc['content'], "\n-----\n")
      chunks_text = "\n".join([
          f"""
          <chunk_{i}>
            Title: {chunk['title']},
            Date: {chunk['date']},
            Category: {chunk['category']},
            URL: {chunk['url']},
            
            Content: {chunk['content']}
          </chunk_{i}>
          """
        for i, (chunk, score) in enumerate(results, start=1)
      ])
      system = f"""
      You are provided with content and metadata from a TechBlog website, use it in answering the user's question
      {chunks_text}
      """
      add_user_message(messages, query)
      response = chat(messages, system=system)
      add_assistant_message(messages, response)

      print("Assistant response: ", text_from_message(response))
    except Exception as e:
      print(str(e))
  

if __name__ == '__main__':
  main()
  
