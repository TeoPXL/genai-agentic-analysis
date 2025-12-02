import faiss
import numpy as np
import pickle
import os


class VectorStore:
    def __init__(self, store_path=os.getenv("VECTORSTORE_PATH","/data/vectorstore.pkl")):
        self.store_path = store_path
        self.index = None
        self.meta = []
        self._load()


    def _load(self):
        if os.path.exists(self.store_path):
            with open(self.store_path, "rb") as f:
                self.index, self.meta = pickle.load(f)
        else:
            self.index = None
            self.meta = []


    def add(self, embedding: np.ndarray, metadata: dict):
        """
        Add an embedding with arbitrary metadata.
        metadata: dict containing any info (e.g., {'severity': 'High', 'finding': 'SQL Injection', 'code': '...'})
        """
        if embedding.ndim == 1:
            vec = embedding.reshape(1, -1)
        else:
            vec = embedding
        
        # Lazy initialization of the index
        if self.index is None:
            dim = vec.shape[1]
            self.index = faiss.IndexFlatL2(dim)

        # Check dimension match
        if vec.shape[1] != self.index.d:
            raise ValueError(f"Embedding dimension mismatch: expected {self.index.d}, got {vec.shape[1]}")

        self.index.add(vec.astype('float32'))
        for _ in range(vec.shape[0]):
            self.meta.append(metadata)
        self._save()


    def search(self, embedding: np.ndarray, k=5):
        if self.index is None or self.index.ntotal == 0:
            return []
        
        if embedding.ndim == 1:
            vec = embedding.reshape(1, -1)
        else:
            vec = embedding

        if vec.shape[1] != self.index.d:
             # If dimensions mismatch on search, we can't search. 
             # Return empty or raise. Returning empty is safer for now to avoid crashing agents.
             print(f"WARN: Search dimension mismatch. Index: {self.index.d}, Query: {vec.shape[1]}")
             return []

        D, I = self.index.search(vec.astype('float32'), k)
        results = []
        for dist, idx in zip(D[0], I[0]):
            if idx < len(self.meta) and idx != -1:
                results.append((self.meta[idx], float(dist)))
        return results


    def _save(self):
        os.makedirs(os.path.dirname(self.store_path) or ".", exist_ok=True)
        if self.index is not None:
            with open(self.store_path, "wb") as f:
                pickle.dump((self.index, self.meta), f)