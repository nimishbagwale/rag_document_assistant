import json
from typing import List
import os
os.environ["SCARF_ANALYTICS"] = "false"

from unstructured.partition.pdf import partition_pdf
from unstructured.chunking.title import chunk_by_title

from langchain_chroma import Chroma
from langchain_core.messages import HumanMessage
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.llms import Ollama
from langchain_core.documents import Document

import torch

def retrieve_ans(query, chat_history=None, persist_directory="db/chroma_db"):
    try:
        device = "cuda" if torch.cuda.is_available() else "cpu"
        embedding_model = HuggingFaceEmbeddings(
            model_name="intfloat/e5-large",
            model_kwargs={"device": device},
            encode_kwargs={"normalize_embeddings": True}
        )
        db = Chroma(
            persist_directory=persist_directory,
            embedding_function=embedding_model,
            collection_metadata={"hnsw:space": "cosine"}
        )

        retriever = db.as_retriever(search_kwargs={"k": 3})
        relevant_docs = retriever.invoke(query)

        # ---------- Build Prompt ----------
        prompt_text = f"""
        You are answering based ONLY on the provided document content.

        User Question:
        {query}

        DOCUMENT CONTENT:
        """

        message_content = [{"type": "text", "text": prompt_text}]

        for i, doc in enumerate(relevant_docs):
            prompt_text += f"\n--- Retrieved Chunk {i+1} ---\n"

            if "original_content" in doc.metadata:
                original_data = json.loads(doc.metadata["original_content"])

                raw_text = original_data.get("raw_text", "")
                tables = original_data.get("table_html", [])
                images = original_data.get("images_base64", [])

                if raw_text:
                    prompt_text += f"\nTEXT:\n{raw_text}\n"

                if tables:
                    prompt_text += "\nTABLES:\n"
                    for j, table in enumerate(tables):
                        prompt_text += f"\nTable {j+1}:\n{table}\n"

                # Add images to multimodal message
                for image_base64 in images:
                    message_content.append({
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{image_base64}"
                        }
                    })

            prompt_text += "\n"

        prompt_text += """
        If the answer is not found in the content above, say:
        "I don't have enough information to answer that question."

        ANSWER:
        """

        message_content[0]["text"] = prompt_text
        message = HumanMessage(content=message_content)

        # Call Ollama
        model = Ollama(model="llama3")
        response = model.invoke([message])

        answer = response.content if hasattr(response, "content") else str(response)

        # ---------- Update Chat History ----------
        if chat_history is None:
            chat_history = []

        chat_history.append({
            "role": "user",
            "content": query
        })

        chat_history.append({
            "role": "assistant",
            "content": answer
        })

        return answer, chat_history

    except Exception as e:
        raise Exception(f"Answer generation failed: {e}")

# def retrieve_ans(query, user_question = None, chat_history = None, persistent_directory ="db/chroma_db") :
#     embedding_model = HuggingFaceEmbeddings(
#             model_name="intfloat/e5-large",
#             model_kwargs={"device": "cuda"},
#             encode_kwargs={"normalize_embeddings": True}
#         )
#     db = Chroma(
#         persist_directory=persistent_directory,
#         embedding_function=embedding_model,
#         collection_metadata={"hnsw:space":"cosine"}
#     )

#     retriever = db.as_retriever(search_kwargs={"k":3})
#     relevant_docs = retriever.invoke(query)

#     combined_input = f"""Based on the following documents, please answer this question : {query} 

#     Documents :
#     {chr(19).join([f"-{doc.page_content}" for doc in relevant_docs])}

#     Please provide a clear and meaningful answer using only the information from these documents. If you can't find the answer in the documents data , just say "I don't have enough information knowledge to answer that question"
#     """
    
#     if chat_history :
#         messages = [
#             SystemMessage(content="You are a helpful assistant that answers question based on provided documents and conversation history."),
#         ] + chat_history + [
#             HumanMessage(content=f"New Question : {combined_input}")
#         ]
#     else :
#         messages = combined_input

#     model = Ollama(model="llama3")
#     result = model.invoke(messages)

#     print(f"Answer : {result}")

#     if not chat_history:
#         chat_history = []
#     if not user_question:
#         user_question = query

#     chat_history.append(HumanMessage(content=user_question))
#     chat_history.append(AIMessage(content=result))

#     return result, chat_history