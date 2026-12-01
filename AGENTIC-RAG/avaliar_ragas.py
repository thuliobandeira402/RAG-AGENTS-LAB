import os
import matplotlib.pyplot as plt
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_huggingface import HuggingFaceEmbeddings

from ragas import evaluate, EvaluationDataset, RunConfig
from ragas.llms import LangchainLLMWrapper
from ragas.embeddings import LangchainEmbeddingsWrapper
from ragas.metrics import (
    Faithfulness,
    ResponseRelevancy,
    LLMContextPrecisionWithReference,
    LLMContextRecall,
)

# Importa diretamente do agent.py dentro de AGENTIC-RAG/
from agent import retriever, conversar_com_agente, chat_history

load_dotenv()

# Diretórios para salvar CSV local e gráfico na raiz do repositório
base_dir = os.path.dirname(os.path.abspath(__file__))
repo_root = os.path.dirname(base_dir)
screenshots_dir = os.path.join(repo_root, "docs", "screenshots")
csv_saida = os.path.join(base_dir, "resultados_ragas.csv")
grafico_saida = os.path.join(screenshots_dir, "ragas_evaluation.png")

# 1. Configura o LLM Juiz (Groq) e os Embeddings locais para o RAGAS
llm_juiz = LangchainLLMWrapper(
    ChatGroq(model="openai/gpt-oss-120b", temperature=0)
)
embeddings_avaliador = LangchainEmbeddingsWrapper(
    HuggingFaceEmbeddings(
        model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    )
)

# 2. Evaluation Dataset (adicione 5 a 8 perguntas baseadas no regras_planilha_paciente.pdf)
casos_de_teste = [
    {
        "user_input": "Qual é o protocolo clínico para picada de escorpião com dor intensa?",
        "reference": "Administrar soro antiescorpiônico conforme gravidade e realizar analgesia para controle da dor.",
    },
    # Adicione aqui mais perguntas reais extraídas do seu regras_planilha_paciente.pdf
]

amostras = []
for caso in casos_de_teste:
    pergunta = caso["user_input"]

    # Limpa o histórico antes de cada pergunta para evitar contaminação entre testes
    chat_history.clear()

    # Recupera os chunks reais do FAISS
    docs = retriever.invoke(pergunta)
    contextos = [doc.page_content for doc in docs]

    # Gera a resposta passando pelo agente completo (com guardrails e XML)
    resposta_gerada = conversar_com_agente(pergunta)

    amostras.append({
        "user_input": pergunta,
        "retrieved_contexts": contextos,
        "response": resposta_gerada,
        "reference": caso["reference"],
    })

eval_dataset = EvaluationDataset.from_list(amostras)

# 3. Executa a avaliação das 4 métricas da Tríade do RAG
resultado = evaluate(
    dataset=eval_dataset,
    metrics=[
        Faithfulness(),
        ResponseRelevancy(strictness=1),
        LLMContextPrecisionWithReference(),
        LLMContextRecall(),
    ],
    llm=llm_juiz,
    embeddings=embeddings_avaliador,
    run_config=RunConfig(max_workers=2),
)

# 4. Exporta CSV e calcula as médias
df = resultado.to_pandas()
df.to_csv(csv_saida, index=False, encoding="utf-8")

# Mapeia os nomes reais das colunas geradas pelo RAGAS
col_precision = (
    "llm_context_precision_with_reference"
    if "llm_context_precision_with_reference" in df.columns
    else "context_precision"
)
col_relevancy = (
    "answer_relevancy"
    if "answer_relevancy" in df.columns
    else "response_relevancy"
)

metricas = ["faithfulness", col_relevancy, col_precision, "context_recall"]
nomes_exibicao = ["Faithfulness", "Answer Relevance", "Context Precision", "Context Recall"]

print("\nResultados detalhados:")
print(df[["user_input"] + metricas])

medias = [df[m].mean() for m in metricas]

# 5. Gera e salva o gráfico escuro pronto para o EVALUATION.md
os.makedirs(screenshots_dir, exist_ok=True)
plt.style.use("dark_background")
fig, ax = plt.subplots(figsize=(8, 4.5))

cores = ["#00D4FF", "#7B61FF", "#00E676", "#FFAB00"]
barras = ax.bar(nomes_exibicao, medias, color=cores, width=0.55)

ax.set_ylim(0, 1.12)
ax.set_ylabel("Score (0.0 a 1.0)", fontsize=11)
ax.set_title("Avaliação RAGAS — Agentic RAG (Média do Dataset)", fontsize=13, pad=14, fontweight="bold")
ax.grid(axis="y", linestyle="--", alpha=0.25)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)

for barra, valor in zip(barras, medias):
    ax.text(
        barra.get_x() + barra.get_width() / 2,
        valor + 0.03,
        f"{valor:.2f}",
        ha="center",
        va="bottom",
        fontsize=11,
        fontweight="bold",
        color="white",
    )

plt.tight_layout()
plt.savefig(grafico_saida, dpi=200)
print(f"\nCSV salvo em: {csv_saida}")
print(f"Gráfico salvo em: {grafico_saida}")