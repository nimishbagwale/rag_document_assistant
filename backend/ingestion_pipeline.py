import json
from typing import List
import os
os.environ["SCARF_ANALYTICS"] = "false"

from unstructured.partition.pdf import partition_pdf
from unstructured.chunking.title import chunk_by_title

import torch

from langchain_chroma import Chroma
from langchain_core.messages import HumanMessage
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.llms import Ollama
from langchain_core.documents import Document

def partition_document(filepath):
    print(f"Partitioning Document: {filepath}")
    elements = partition_pdf(
        filename=filepath,
        strategy="hi_res",
        infer_table_structure=True,
        extract_image_block_types=["Image"],
        extract_image_block_to_payload=True
    )
    print(f"Extracted {len(elements)} elements from {filepath}")
    return elements

def create_chunks_by_title(elements):
    print("Creating smart chunks ....")
    chunks = chunk_by_title(
        elements=elements,
        max_characters=3000,
        new_after_n_chars=2400,
        combine_text_under_n_chars=500
    )
    print(f"Created {len(chunks)} chunks.")
    return chunks

def seperate_content_types(chunk):
    content = {
        'text': chunk.text,
        'tables': [],
        'images': [],
        'types': ['text']
    }
    if hasattr(chunk, 'metadata') and hasattr(chunk.metadata, 'orig_elements'):
        for element in chunk.metadata.orig_elements:
            element_type = type(element).__name__
            if element_type=='Table':
                content['types'].append('table')
                table_html = getattr(element.metadata, 'text_as_html', element.text)
                content['tables'].append(table_html)
            elif element_type=='Image':
                if hasattr(element, 'metadata') and hasattr(element.metadata, 'image_base64'):
                    content['types'].append('image')
                    content['images'].append(element.metadata.image_base64)
    content['types'] = list(set(content['types']))
    return content

def create_llm_summary(text, tables, images):
    try:
        model = Ollama(model="llama3")
        prompt_text = f"""You are creating a searchable description for document content retrieval ,

        CONTENT TO ANALYZE:
        TEXT CONTENT:
        {text}
        """

        if tables:
            prompt_text += "TABLES:\n"
            for i, table in enumerate(tables):
                prompt_text += f"Table no. {i+1}:\n{table}\n\n"
                prompt_text += """
                YOUR TASK:
                Generate a  comprehensive, searchable description that covers:
                1. Key facts, numbers, data points from text and tables
                2. Main concepts and points discussed
                3. Questions this content could answer
                4. Visual content analysis (charts, diagrams, patterns in images)
                5. Alternative search terms user might use 

                Make it detailed and searchable - prioritize findability or brevity 

                SEACHABLE DESCRIPTION"""
        message_content = [{"type":"text", "text":prompt_text}]

        if images:
            for image_base64 in images:
                message_content.append({
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:image/jpeg;base64,{image_base64}"
                    }
                })
        
        message = HumanMessage(content=message_content)
        response = model.invoke([message])

        return response
    except Exception as e :
        print(f"AI Summary failed {e}")
        summary += f"{text[:500]}..."
        if tables :
            summary += f" [Contains {len(tables)} tables(s)]"
        if images :
            summary += f" [Contains {len(images)} image(s)]"

        return summary
    
def summarize_chunks(chunks):
    print("Processing chunks with the LLM ...")
    langchain_documents = []
    total_chunks = len(chunks)
    for i, chunk in enumerate(chunks):
        current_chunk = i+1
        print(f"Processing chunk {current_chunk}/{total_chunks} ...")
        content = seperate_content_types(chunk)
        print(f"    Types found: {content['types']}")
        print(f"    Tables: {len(content['tables'])}, Images: {len(content['images'])}")

        if content['tables'] or content['images']:
            print("     -> Creating LLM summary for mixed content...")
            try:
                enhanced_content = create_llm_summary(
                    content['text'] ,
                    content['tables'] ,
                    content['images']
                )
                print(f"     -> Summary created ")
            except Exception as e :
                print(f"    -> Summary creation failed {e}")
                enhanced_content = content['text']
        else :
            print("     -> Using raw text (no images/tables)")
            enhanced_content = content['text']         
        
        doc = Document(
            page_content=enhanced_content,
            metadata={
                "original_content" : json.dumps({
                    "raw_text": content['text'],
                    "table_html": content['tables'],
                    "images_base64": content['images']
                })
            }
        )

        langchain_documents.append(doc)

    print(f"--- [ Processed {len(langchain_documents)} chunks ]")
    return langchain_documents

def create_vector_store(documents, persist_directory="db/chroma_db"):
    print("\nCreating embeddings and storing in ChromaDB ...")
    device = "cuda" if torch.cuda.is_available() else "cpu"
    embedding_model = HuggingFaceEmbeddings(
        model_name="intfloat/e5-large",
        model_kwargs={"device": device},
        encode_kwargs={"normalize_embeddings": True}
    )
    print("-- Creating vector store --")
    vector_store = Chroma.from_documents(
        documents=documents,
        embedding=embedding_model,
        persist_directory=persist_directory,
        collection_metadata={"hnsw:space": "cosine"}
    )
    print("-- Finished creating vector store --")
    print(f"Vector store created and saved to {persist_directory}")

def process_pdf(pdf_path, persist_directory):
    try :
        elements = partition_document(pdf_path)
        chunks = create_chunks_by_title(elements)
        processed_chunks = summarize_chunks(chunks)
        create_vector_store(processed_chunks, persist_directory)
    except Exception as e :
        print(f"--- File Saving Failed: {e}")
        print(f"Sorry, I encountered an error while saving the file {pdf_path}.")



# FOR SIMPLE TEXT DOCS

# def load_docs(doc_path="docs"):
#     print(f"Loading document {doc_path}")

#     if not os.path.exists(doc_path):
#         raise FileNotFoundError(f"No such directory/file exists {doc_path}. Please check again for the file path.")
    
#     loader = DirectoryLoader(
#         path=doc_path,
#         glob="*.txt",
#         loader_cls=TextLoader,
#         loader_kwargs={"encoding": "utf-8"}
#     )

#     documents = loader.load()

#     if len(documents)==0 :
#         raise FileNotFoundError(f"No .txt files in the directory {doc_path}. Pleae add your documents")

#     for i, doc in enumerate(documents[:2]):
#         print(f"\nDocument {i+1} :");
#         print(f"Source: {doc.metadata['source']}")
#         print(f"Content Length: {len(doc.page_content)} characters")
#         print(f"Content preview: {doc.page_content[:100]} ...")
#         print(f"Metadata: {doc.metadata}")

#     return documents

# def split_documents(documents, chunk_size=1000, chunk_overlap=0):
#     print("Splitting documents into chunks ...")

#     text_splitter = CharacterTextSplitter(
#         chunk_size=chunk_size,
#         chunk_overlap=chunk_overlap
#     )

#     chunks = text_splitter.split_documents(documents)
#     for chunk in chunks:
#         chunk.page_content = "passage: " + chunk.page_content

#     if chunks :
#         for i, chunk in enumerate(chunks[:2]):
#             print(f"\nCHUNK {i+1} ---")
#             print(f"Source: {chunk.metadata['source']}")
#             print(f"Length: {len(chunk.page_content)} characters")
#             print(f"Content:")
#             print(chunk.page_content)
#             print("-"*50)
#         if len(chunks)>5 :
#             print(f"\n ..... and {len(chunks)-5} more chunks ")

#     return chunks

# def create_vector_store(chunks, persist_directory="db/chroma_db"):
#     print("Creating embeddings using E5-large and storing in ChromaDB ... ")

#     device = "cuda" if torch.cuda.is_available() else "cpu"
#     embedding_model = HuggingFaceEmbeddings(
#         model_name="intfloat/e5-large",
#         model_kwargs={"device": device},  # use "cpu" if no GPU
#         encode_kwargs={"normalize_embeddings": True}
#     )

#     print("--- Creating vector store ---")

#     vectorstore = Chroma.from_documents(
#         documents=chunks,
#         embedding=embedding_model,
#         persist_directory=persist_directory,
#         collection_metadata={"hnsw:space": "cosine"}
#     )

#     print("--- Finished creating vector store ---")
#     print(f"--- Vector store created and saved to {persist_directory} ---")

#     return vectorstore

# def process_pdf(pdf_path, persist_direct) :
#     documents = load_docs(pdf_path)
#     chunks = split_documents(documents)
#     vectorstore = create_vector_store(chunks)

# if __name__ == "__main__":
#     main()