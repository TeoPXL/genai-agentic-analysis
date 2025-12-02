from embeddings import embed_text
from vectorstore import VectorStore




def retrieve_context(query: str, store: VectorStore, k=5):
    q_emb = embed_text(query)
    results = store.search(q_emb, k)
    formatted = []
    for meta, dist in results:
        # Generic formatting: print all keys except 'code' if it's too long, or just print specific ones if they exist
        # Let's try to be smart: if 'finding' and 'severity' exist, highlight them.
        if 'finding' in meta and 'severity' in meta:
            content = f"Severity: {meta['severity']} | Finding: {meta['finding']}"
            if 'suggestion' in meta:
                content += f" | Suggestion: {meta['suggestion']}"
        elif 'text' in meta: # Backward compatibility
             content = f"Severity:{meta.get('severity', 'Unknown')} | {meta['text']}"
        else:
            content = str(meta)
            
        formatted.append(f"{content} (Dist: {dist:.4f})")
    return "\n---\n".join(formatted), q_emb