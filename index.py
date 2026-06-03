from models import generate_embedding, VectorIndex, BM25Index
import voyageai
import json
import pickle
import time
import os
vo = voyageai.Client() # type: ignore

CHUNKS_PATH = 'data/chunks.jsonl'
BATCH_SIZE = 128
VECTOR_PICKLE_PATH = 'data/vector_index.pkl'
BM25_PICKLE_PATH = 'data/bm25_index.pkl'
CHECKPOINT_FILE = "data/temp_embeddings.json"
start_index = 0
documents_embeddings = []


def load_all_chunks():
  chunks = []
  try:
    with open(CHUNKS_PATH, 'r') as file:
      for line in file:
        clean_line = line.strip()
        if clean_line:
          item = json.loads(clean_line)
          chunks.append(item)
    return chunks
  except FileNotFoundError:
    return []
  except Exception as e:
    raise e
  
  
def load_from_checkpoint():
  global start_index, documents_embeddings
  if os.path.exists(CHECKPOINT_FILE):
    with open(CHECKPOINT_FILE, 'r') as file:
      data = json.load(file)
      
    start_index = data['start_index']
    documents_embeddings = data['embeddings']
    print(f"Resuming from index {start_index}. Already have {len(documents_embeddings)} vectors.")
    return documents_embeddings, start_index
  else:
    print("No checkpoint found. Starting from the beginning.")
    start_index = 0
    documents_embeddings = []
    return documents_embeddings, start_index
    
def generate_document_embeddings(chunks):
  global start_index, documents_embeddings
  for attempt in range(3):
    try:
      is_list = isinstance(chunks, list)
      input = chunks if is_list else [chunks]
      for i in range(start_index, len(input), BATCH_SIZE):
        print(f"Embedding about to start, index: {i}, current batch: {i + BATCH_SIZE}")
        embedding = vo.embed(
          input[i : i + BATCH_SIZE],
          model="voyage-4-large",
          input_type="document",
        )
        documents_embeddings.extend(embedding.embeddings)
        checkpoint_data = {
          'start_index': i + BATCH_SIZE,
          'embeddings': documents_embeddings
        }
        with open(CHECKPOINT_FILE, 'w') as file:
          json.dump(checkpoint_data, file)
        
        print("Embedding done, preparing to go to sleep")
        if i + BATCH_SIZE < len(input):
          time.sleep(60)
      return documents_embeddings
    except Exception as e:
      print(f"Error in generate_document_embeddings, attempt {attempt + 1}: {str(e)}")
      time.sleep(60)
  raise ValueError("Failed to generate document embeddings after 3 attempts.")

  

def pickle_indexes_to_file(indexes):
  for index, path in indexes:
    try:
        print(f"Ready to Pickle to {path}")
        with open(path, 'wb') as file:
          pickle.dump(index, file)
        print(f"Pickle successfully to {path}")
    except Exception as e:
      raise e

def main():
  try:
    chunks = load_all_chunks()
    load_from_checkpoint()
    vector_index = VectorIndex(embedding_fn=generate_document_embeddings)
    vector_index.add_documents([chunk for chunk in chunks])
    bm25_index = BM25Index()
    bm25_index.add_documents([chunk for chunk in chunks])
    pickle_indexes_to_file([(vector_index, VECTOR_PICKLE_PATH), (bm25_index, BM25_PICKLE_PATH)])
      
  except Exception as e:
    print(e)
    
# if __name__ == '__main__':
#   main()