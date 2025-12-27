"""
Efficient embeddings for filtered page sets.
"""
import gc
import time
from typing import List, Dict, Any, Tuple, Optional
import numpy as np
from openai import OpenAI

EMBEDDING_MODEL = "text-embedding-3-small"


def get_embeddings(
    client: OpenAI, 
    texts: List[str], 
    batch_size: int = 15,
) -> List[List[float]]:
    """Get embeddings with batching."""
    all_embeddings = []
    total = len(texts)
    
    for i in range(0, total, batch_size):
        batch = texts[i:i + batch_size]
        
        # Clean texts
        cleaned_batch = []
        for t in batch:
            t = t.strip() if t else ""
            if not t:
                t = "empty page"
            if len(t) > 6000:
                t = t[:6000]
            cleaned_batch.append(t)
        
        # API call
        response = client.embeddings.create(
            model=EMBEDDING_MODEL,
            input=cleaned_batch,
        )
        embeddings = [item.embedding for item in response.data]
        all_embeddings.extend(embeddings)
        
        # Progress
        processed = min(i + batch_size, total)
        if processed % 30 == 0 or processed == total:
            print(f"      Embedded: {processed}/{total}")
        
        time.sleep(0.2)  # Rate limit friendly
    
    return all_embeddings


class ChunkIndex:
    """Semantic search index."""
    
    def __init__(self, chunks: List[Dict[str, Any]], client: OpenAI):
        self.client = client
        self.chunks = chunks
        self.embeddings: Optional[np.ndarray] = None
        
        print(f"  Building index for {len(chunks)} chunks...")
        self._build_index()
    
    def _build_index(self):
        texts = [c["combined"] for c in self.chunks]
        emb_list = get_embeddings(self.client, texts)
        self.embeddings = np.array(emb_list, dtype=np.float32)
        del emb_list
        gc.collect()
        print(f"  ✓ Index built. Shape: {self.embeddings.shape}")
    
    def search(self, query: str, top_k: int = 10) -> List[Tuple[Dict[str, Any], float]]:
        """Search for relevant chunks."""
        # Get query embedding
        response = self.client.embeddings.create(
            model=EMBEDDING_MODEL,
            input=[query],
        )
        query_emb = np.array(response.data[0].embedding, dtype=np.float32)
        
        # Cosine similarity
        query_norm = query_emb / (np.linalg.norm(query_emb) + 1e-9)
        emb_norms = np.linalg.norm(self.embeddings, axis=1, keepdims=True) + 1e-9
        embeddings_norm = self.embeddings / emb_norms
        similarities = np.dot(embeddings_norm, query_norm)
        
        # Get top-k
        top_indices = np.argsort(similarities)[-top_k:][::-1]
        
        results = []
        for idx in top_indices:
            results.append((self.chunks[idx], float(similarities[idx])))
        
        return results
    
    def search_with_boost(
        self, 
        query: str, 
        boost_pages: List[int], 
        top_k: int = 10,
        boost_weight: float = 0.3,
    ) -> List[Tuple[Dict[str, Any], float]]:
        """Search with boosting for specific pages."""
        response = self.client.embeddings.create(
            model=EMBEDDING_MODEL,
            input=[query],
        )
        query_emb = np.array(response.data[0].embedding, dtype=np.float32)
        
        # Cosine similarity
        query_norm = query_emb / (np.linalg.norm(query_emb) + 1e-9)
        emb_norms = np.linalg.norm(self.embeddings, axis=1, keepdims=True) + 1e-9
        embeddings_norm = self.embeddings / emb_norms
        similarities = np.dot(embeddings_norm, query_norm)
        
        # Boost specific pages
        for i, chunk in enumerate(self.chunks):
            if chunk["page"] in boost_pages:
                similarities[i] += boost_weight
        
        top_indices = np.argsort(similarities)[-top_k:][::-1]
        
        results = []
        for idx in top_indices:
            results.append((self.chunks[idx], float(similarities[idx])))
        
        return results
    
    def cleanup(self):
        if self.embeddings is not None:
            del self.embeddings
            self.embeddings = None
        gc.collect()
