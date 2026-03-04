from langchain_community.retrievers import BM25Retriever
from langchain_chroma import Chroma  
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.llms import Ollama
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from langchain_core.documents import Document

from ingestion_pipeline import load_docs, split_documents

docs = load_docs("docs")
chunks = split_documents(docs)
# lang_docs = [Document(page_content=chunk,metadata={"source":f"chunk{i}"}) for i,chunk in enumerate(chunks)]

print("Setting up vector retriever ...")
embedding_model = HuggingFaceEmbeddings(
    model_name="intfloat/e5-large",
    model_kwargs={"device": "cuda"},
    encode_kwargs={"normalize_embeddings": True}
)
vector_store = Chroma.from_documents(
    documents=chunks,   # ✔ use chunks
    embedding=embedding_model,
    collection_metadata={"hnsw:space":"cosine"}
)
vector_ret = vector_store.as_retriever(search_kwargs={"k":3})
query = "query: space exploration company"
print(f"Testing: {query}")
test_docs = vector_ret.invoke(query)
for text in test_docs[:2] :
    print(f"found : {text}")

print(f"Setting up BM25 retriever ...")
bm25_ret = BM25Retriever.from_documents(chunks)
bm25_ret.k = 3
query = "mars"
print(f"Testing: {query}")
test_docs = bm25_ret.invoke(query)
for text in test_docs[:2]:
    print(f"found : {text}")