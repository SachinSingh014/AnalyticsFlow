import re
from typing import Dict, Any

ANALYTICAL_TERMS = {
    "growth", "increase", "decrease", "average", "compare", "trend", 
    "difference", "sum", "total", "count", "min", "max", "percentage", 
    "ratio", "proportion", "change", "variance"
}

STOPWORDS = {
    "what", "was", "the", "from", "to", "in", "is", "of", "how", "many", 
    "did", "have", "who", "are", "do", "does", "on", "at", "for", "and", 
    "or", "a", "an", "with", "by", "it", "its", "about", "which"
}

def tokenize(text: str) -> list[str]:
    if not text:
        return []
    text = text.lower()
    # Replace punctuation with spaces except for decimal points in numbers
    text = re.sub(r'[^\w\s\.]', ' ', text)
    return [w.strip('.') for w in text.split() if w.strip('.')]

def extract_numbers(tokens: list[str]) -> set[str]:
    nums = []
    for t in tokens:
        if re.match(r'^\d+(\.\d+)?$', t):
            nums.append(t)
    return set(nums)

def extract_keywords(tokens: list[str]) -> set[str]:
    return {
        t for t in tokens 
        if t not in STOPWORDS 
        and t not in ANALYTICAL_TERMS 
        and not re.match(r'^\d+(\.\d+)?$', t)
    }

def calculate_hybrid_score(query_text: str, chunk_text: str, semantic_score: float) -> Dict[str, Any]:
    query_tokens = tokenize(query_text)
    chunk_tokens = tokenize(chunk_text)
    
    query_nums = extract_numbers(query_tokens)
    chunk_nums = extract_numbers(chunk_tokens)
    
    query_kws = extract_keywords(query_tokens)
    chunk_kws = extract_keywords(chunk_tokens)
    
    # Calculate overlaps
    num_overlap = query_nums.intersection(chunk_nums)
    kw_overlap = query_kws.intersection(chunk_kws)
    
    # Boosts and Penalties
    kw_penalty = 0.0
    if len(query_kws) > 0 and len(kw_overlap) == 0:
        kw_penalty = -0.15
    elif len(query_kws) > 0:
        kw_penalty = 0.05 * (len(kw_overlap) / len(query_kws))
        
    num_boost = 0.0
    if len(query_nums) > 0:
        num_boost = 0.1 * (len(num_overlap) / len(query_nums))
        
    hybrid_score = semantic_score + kw_penalty + num_boost
    
    return {
        "hybrid_score": hybrid_score,
        "semantic_score": semantic_score,
        "kw_overlap": list(kw_overlap),
        "num_overlap": list(num_overlap),
        "query_kws": list(query_kws),
        "query_nums": list(query_nums)
    }
