import numpy as np
from sentence_transformers import SentenceTransformer
import faiss

class VectorStore:
    def __init__(self):
        self.model = SentenceTransformer("all-MiniLM-L6-v2")
        self.index = None
        self.documents = []
    
    def add_documents(self, chunks: list):
        """Add document chunks to vector store."""
        texts = [c["text"] for c in chunks]
        embeddings = self.model.encode(texts, convert_to_numpy=True)
        
        # Create FAISS index
        dim = embeddings.shape[1]
        self.index = faiss.IndexFlatL2(dim)
        self.index.add(np.array(embeddings).astype('float32'))
        
        self.documents = chunks
    
    def search(self, query: str, k: int = 3) -> list:
        """Retrieve top-k relevant chunks."""
        query_embedding = self.model.encode(query, convert_to_numpy=True)
        distances, indices = self.index.search(np.array([query_embedding]).astype('float32'), k)
        
        results = []
        for idx in indices[0]:
            if idx < len(self.documents):
                results.append(self.documents[idx])
        
        return results

vector_store = VectorStore()
