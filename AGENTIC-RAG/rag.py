import os
import hashlib
from dotenv import load_dotenv
from langchain_community.document_loaders import PyMuPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings

load_dotenv()

main_dir = os.path.dirname(os.path.abspath(__file__))
faiss_index = os.path.join(main_dir, "faiss_index")

embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
)


def calcular_hash_sha256(caminho_arquivo: str) -> str:
    """Calcula o hash SHA-256 de um arquivo em blocos para verificar integridade."""
    sha256 = hashlib.sha256()
    with open(caminho_arquivo, "rb") as f:
        for bloco in iter(lambda: f.read(4096), b""):
            sha256.update(bloco)
    return sha256.hexdigest()


def carregar_vector_store():
    """Carrega o índice FAISS validando integridade SHA-256 ou cria um novo a partir do PDF."""
    pkl_path = os.path.join(faiss_index, "index.pkl")
    hash_path = os.path.join(faiss_index, "index.pkl.sha256")

    if os.path.isdir(faiss_index):
        if not os.path.exists(hash_path):
            raise RuntimeError("Arquivo de hash SHA-256 ausente. Índice bloqueado por segurança.")

        hash_atual = calcular_hash_sha256(pkl_path)
        with open(hash_path, "r", encoding="utf-8") as f:
            hash_salvo = f.read().strip()

        if hash_atual != hash_salvo:
            raise RuntimeError(
                "ALERTA DE SEGURANÇA (AppSec): O arquivo index.pkl foi adulterado! Execução bloqueada."
            )

        vectorstore = FAISS.load_local(
            folder_path=faiss_index,
            embeddings=embeddings,
            allow_dangerous_deserialization=True,
        )
    else:
        pdf_path = os.path.join(main_dir, "regras_planilha_paciente.pdf")
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"O arquivo {pdf_path} não foi encontrado.")

        loader = PyMuPDFLoader(pdf_path)
        docs = loader.load()

        splitter = RecursiveCharacterTextSplitter(
            chunk_size=800,
            chunk_overlap=200,
        )

        splits = splitter.split_documents(docs)
        vectorstore = FAISS.from_documents(splits, embeddings)
        vectorstore.save_local(faiss_index)

        hash_gerado = calcular_hash_sha256(pkl_path)
        with open(hash_path, "w", encoding="utf-8") as f:
            f.write(hash_gerado)

    return vectorstore


def carregar_retriever():
    """Retorna o retriever configurado com limite enxuto (k=4) para evitar Context Flooding."""
    vectorstore = carregar_vector_store()
    return vectorstore.as_retriever(search_kwargs={"k": 4})