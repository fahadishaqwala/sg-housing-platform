import os
from dotenv import load_dotenv

load_dotenv()

# Test 1: Mistral API
print("Testing Mistral API...")
from mistralai.client import Mistral

client = Mistral(api_key=os.environ["MISTRAL_API_KEY"])
resp = client.chat.complete(
    model="mistral-small-latest",
    messages=[{"role": "user", "content": "Reply with exactly: OK"}],
)
print(f"  Mistral response: {resp.choices[0].message.content}")
print("  ✓ Mistral API works\n")

# Test 2: HuggingFace local embedding model
print("Testing HuggingFace local embeddings (downloads ~130MB first run)...")
from sentence_transformers import SentenceTransformer

# Using bge-small for fast first download; we'll swap to bge-large later if quality matters
model = SentenceTransformer("BAAI/bge-small-en-v1.5")
emb = model.encode("Singapore HDB resale prices in Punggol")
print(f"  Embedding shape: {emb.shape}")
print(f"  First 5 values: {emb[:5]}")
print("  ✓ HuggingFace sentence-transformers works\n")

print("✓ Both providers ready")
