from src.utils.pdf_loader import pdf_loader
from src.utils.text_chunker import chunker
from src.utils.vector_store import vector_store
from src.utils.llm_provider import llm
from src.utils.logging import logger
import json

class RAGAgent:
    def __init__(self):
        self.vector_store = vector_store
        self._initialize_knowledge_base()
    
    def _initialize_knowledge_base(self):
        """Load PDFs, chunk, embed, index."""
        documents = pdf_loader.load_pdfs()
        
        all_chunks = []
        for doc_name, doc_text in documents.items():
            chunks = chunker.chunk(doc_text, source=doc_name)
            all_chunks.extend(chunks)
        
        self.vector_store.add_documents(all_chunks)
        logger.info("knowledge_base_initialized", total_chunks=len(all_chunks), total_docs=len(documents))
    
    def retrieve(self, query: str, k: int = 3) -> list:
        """Retrieve relevant chunks from vector store."""
        results = self.vector_store.search(query, k=k)
        return results
    
    def synthesize(self, query: str, context_chunks: list) -> str:
        """Use Claude to synthesize answer from retrieved context."""
        context = "\n\n".join([f"[{c['source']}] {c['text']}" for c in context_chunks])
        
        prompt = f"""You are a helpful assistant answering questions about Singapore HDB housing regulations.

Context from regulations:
{context}

Question: {query}

Answer based ONLY on the context above. If information is not in context, say "Not found in regulations."
Include source citations [source_name] when referencing specific documents."""
        
        response = llm.invoke([{"role": "user", "content": prompt}], temperature=0.5)
        return response
    
    def query(self, user_question: str) -> dict:
        """Full RAG pipeline: retrieve → synthesize."""
        # Step 1: Retrieve
        retrieved = self.retrieve(user_question, k=3)
        
        if not retrieved:
            return {
                "success": False,
                "question": user_question,
                "error": "No relevant documents found",
            }
        
        # Step 2: Synthesize
        answer = self.synthesize(user_question, retrieved)
        
        logger.info("rag_query", question=user_question[:50], chunks_retrieved=len(retrieved))
        
        return {
            "success": True,
            "question": user_question,
            "answer": answer,
            "sources": [c["source"] for c in retrieved],
            "retrieved_context": [c["text"][:100] for c in retrieved],
        }

rag_agent = RAGAgent()
