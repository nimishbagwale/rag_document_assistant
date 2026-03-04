# RAG Desktop Assistant (Electron + FastAPI + LangChain)

A desktop Retrieval-Augmented Generation (RAG) application built using:

* **FastAPI** (Python backend API)
* **LangChain** (retrieval orchestration)
* **ChromaDB** (vector database)
* **SentenceTransformers** (embeddings)
* **Ollama** (local LLM inference)
* **React + Electron** (desktop frontend)

This application allows users to upload documents, index them into a vector store, and query them using a locally running Large Language Model.

---

# 📌 Architecture Overview

The system consists of two independent components:

## 1️⃣ Backend (Python)

Responsible for:

* Document ingestion
* Text chunking
* Embedding generation
* Vector storage (ChromaDB)
* Query retrieval
* LLM response generation via Ollama

## 2️⃣ Frontend (Electron + React)

Responsible for:

* Desktop UI
* File uploads
* Sending queries to backend
* Displaying responses

These two systems communicate via HTTP.

---

# 🧠 Features

* Local-first architecture (no cloud dependency)
* Semantic document search
* Context-aware responses
* Persistent vector database
* Desktop application packaging
* Modular backend design

---

# 📂 Project Structure

```
RAG-Project/
│
├── backend/
│   ├── api.py
│   ├── retriever.py
│   ├── ingestion_pipeline.py
│   └── requirements.txt
│
├── frontend/
│   ├── package.json
│   ├── electron/
│   └── src/
│
├── .gitignore
└── README.md
```

---

# ⚙️ Prerequisites

Install the following before setup:

* **Python 3.10+**
* **Node.js 18+**
* **npm** (comes with Node.js)
* **Ollama** installed locally

Verify installations:

```
python --version
node --version
npm --version
ollama --version
```

---

# 🧪 Backend Setup

Navigate to backend directory:

```
cd backend
```

## 1️⃣ Create Virtual Environment

### Windows:

```
python -m venv rag_env
rag_env\Scripts\activate
```

### macOS / Linux:

```
python3 -m venv rag_env
source rag_env/bin/activate
```

## 2️⃣ Install Dependencies

```
pip install -r requirements.txt
```

## 3️⃣ Pull Required LLM (Example)

```
ollama pull mistral
```

(Replace with the model used in your code.)

## 4️⃣ Start Backend Server

```
uvicorn api:app --reload
```

Backend runs at:

```
http://127.0.0.1:8000
```

---

# 💻 Frontend Setup

Open a new terminal.

```
cd frontend
```

## 1️⃣ Install Node Dependencies

```
npm install
```

This installs:

* React
* Electron
* Vite
* Other frontend dependencies

## 2️⃣ Run in Development Mode

```
npm run dev
```

Or launch Electron:

```
npm run electron
```

---

# 🏗️ Production Build

## Build Frontend

```
npm run build
```

## Package Electron App

```
npm run electron-build
```

(Output location depends on your electron-builder configuration.)

---

# 🔄 Workflow Summary (After Cloning)

Anyone cloning the repository must run:

## Backend

```
cd backend
python -m venv rag_env
rag_env\Scripts\activate
pip install -r requirements.txt
uvicorn api:app --reload
```

## Frontend

```
cd frontend
npm install
npm run electron
```

---

# 🗄️ Data Storage

* Vector database stored locally (ChromaDB directory)
* Uploaded documents stored locally
* No external database required

Ensure these directories are excluded in `.gitignore`.

---

# 🔐 Security Notes

* This project runs locally.
* Ollama serves models locally.
* No external API keys required unless explicitly configured.
* Not production hardened by default.

---

# 🧩 Customization

You can modify:

* Embedding model (SentenceTransformers)
* LLM model (Ollama)
* Chunk size / overlap
* Retrieval strategy
* UI styling (React)

---

# 🛠️ Troubleshooting

## Backend Not Starting

* Ensure virtual environment is activated
* Confirm dependencies installed
* Check Ollama is running

## Ollama Not Responding

```
ollama list
```

Ensure the model is installed.

## CORS Errors

Verify FastAPI CORS middleware configuration.

---

# 📈 Future Improvements

* Streaming responses
* Authentication layer
* Multi-user support
* Model switching from UI
* Docker containerization
* Cloud deployment support

---


# 👨‍💻 Author

Nimish Bagwale
https://github.com/nimishbagwale

---

# 🚀 Final Notes

This project demonstrates a full-stack local RAG architecture combining:

* Retrieval
* Embeddings
* Vector search
* Local LLM inference
* Desktop application packaging

It is suitable for:

* Research
* Academic demonstration
* AI portfolio projects
* Offline knowledge assistants

---

End of README
