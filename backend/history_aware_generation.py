from langchain_chroma import Chroma
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.llms import Ollama
from retriever import retrieve_ans
import os
import warnings

warnings.filterwarnings("ignore")

os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"

from transformers import logging
logging.set_verbosity_error()

persistent_directory ="db/chroma_db"

embedding_model = HuggingFaceEmbeddings(
        model_name="intfloat/e5-large",
        model_kwargs={"device": "cuda"},  # use "cpu" if no GPU
        encode_kwargs={"normalize_embeddings": True}
    )

db = Chroma(
    persist_directory=persistent_directory,
    embedding_function=embedding_model
)

model = Ollama(model="llama3")

def ask_question(user_question, chat_history) :
    print(f"You asked : {user_question}")
    if chat_history :
        messages = [
            SystemMessage(content="Given the chat history, rewrite the question to be standalone and searchable. Just return the rewritten question."),
        ] + chat_history + [
            HumanMessage(content=f"New Question : {user_question}")
        ]
        result = model.invoke(messages)
        search_question = result.strip()
        print(f"Searching for {search_question}")
    else :
        search_question = user_question
    answer, updated_history = retrieve_ans(search_question,user_question,chat_history)
    return updated_history

def histAware_start_chat():
    print("Ask me questions! Type 'quit' to exit.")
    chat_history = []
    while(True):
        quest = input("\nYour Question: ")
        if quest.lower() == 'quit' :
            print("GoodBye!!")
            break
        chat_history = ask_question(quest, chat_history)

if __name__ == "__main__" :
    histAware_start_chat()