from pathlib import Path
from typing import List, Dict
import re

KNOWLEDGE_DIR = Path(__file__).resolve().parent.parent.parent / "knowledge"

class RAGChunk:
    def __init__(self, doc_name: str, title: str, content: str, keywords: List[str]):
        self.doc_name = doc_name
        self.title = title
        self.content = content
        self.keywords = [k.lower() for k in keywords]

class KnowledgeBaseRAG:
    def __init__(self, knowledge_dir: Path = KNOWLEDGE_DIR):
        self.knowledge_dir = knowledge_dir
        self.chunks: List[RAGChunk] = []
        self._load_knowledge()

    def _load_knowledge(self):
        """Loads and chunks all markdown files from the knowledge directory."""
        if not self.knowledge_dir.exists():
            return

        for md_file in self.knowledge_dir.glob("*.md"):
            try:
                text = md_file.read_text(encoding="utf-8")
                doc_name = md_file.stem
                
                # Split by markdown headers (## or #)
                sections = re.split(r"\n(?=##?\s+)", text)
                for section in sections:
                    lines = [line.strip() for line in section.strip().split("\n") if line.strip()]
                    if not lines:
                        continue
                    header = lines[0].replace("#", "").strip()
                    body = "\n".join(lines[1:]) if len(lines) > 1 else section
                    
                    # Generate keywords
                    words = re.findall(r"\b[a-zA-Z]{3,}\b", section.lower())
                    keywords = list(set(words))
                    
                    self.chunks.append(RAGChunk(
                        doc_name=doc_name,
                        title=header,
                        content=body,
                        keywords=keywords
                    ))
            except Exception as e:
                print(f"Error loading {md_file}: {e}")

    def retrieve(self, query: str, age: int, conditions: List[str], top_k: int = 3) -> List[Dict[str, str]]:
        """
        Retrieves top-k relevant guideline chunks based on user age, conditions, and query context.
        """
        if not self.chunks:
            return []

        # Determine age bracket document
        age_focus = "children" if age < 18 else ("seniors" if age >= 65 else "adults")
        
        query_tokens = set(re.findall(r"\b[a-zA-Z]{3,}\b", query.lower()))
        condition_tokens = set()
        for c in conditions:
            condition_tokens.update(re.findall(r"\b[a-zA-Z]{3,}\b", c.lower()))

        scored_chunks = []
        for chunk in self.chunks:
            score = 0
            # Direct match to user age group
            if age_focus in chunk.doc_name:
                score += 5
            
            # Match condition tokens
            for c_token in condition_tokens:
                if c_token in chunk.keywords:
                    score += 4
                if c_token in chunk.title.lower():
                    score += 6

            # Match query tokens
            for q_token in query_tokens:
                if q_token in chunk.keywords:
                    score += 1
                if q_token in chunk.title.lower():
                    score += 2

            scored_chunks.append((score, chunk))

        # Sort by score descending
        scored_chunks.sort(key=lambda x: x[0], reverse=True)
        top_results = scored_chunks[:top_k]

        return [
            {
                "doc": chunk.doc_name,
                "title": chunk.title,
                "content": chunk.content[:800] # Truncate gracefully if long
            }
            for score, chunk in top_results
        ]

# Global singleton
rag_engine = KnowledgeBaseRAG()
