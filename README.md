# 🧬 RAG-AGENTS-LAB

### Progressive AI Engineering Lab: From Basic RAG to Agentic NLP Pipelines with AppSec

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-Web%20App-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![LangChain](https://img.shields.io/badge/LangChain-RAG%20%26%20Tools-1C3C3C?style=for-the-badge&logo=langchain&logoColor=white)](https://www.langchain.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-Agent%20Orchestration-FF4B4B?style=for-the-badge)](https://langchain-ai.github.io/langgraph/)
[![HuggingFace](https://img.shields.io/badge/HuggingFace-BERT%20NER-F9AB00?style=for-the-badge&logo=huggingface&logoColor=black)](https://huggingface.co/)
[![Pydantic](https://img.shields.io/badge/Pydantic-AppSec-E92063?style=for-the-badge&logo=pydantic&logoColor=white)](https://docs.pydantic.dev/)

**RAG-AGENTS-LAB** é um laboratório prático de desenvolvimento de aplicações de Inteligência Artificial. O projeto evolui em 4 estágios arquiteturais, começando por uma simples Busca Vetorial (RAG) até culminar em um **Agente Clínico Autônomo** protegido por guardrails de segurança cibernética (AppSec) e modelos determinísticos de NLP (BERT).

---

## 📸 Visual Tour & Interface Gallery

> 💡 *Dica: Clique nas imagens para expandir..*

| **1. Módulo BERT NER & AppSec (Nível 4)** | **2. Monitor de Segurança (CSV Injection / DoS)** |
| :---: | :---: |
| ![BERT NER Interface](./docs/screenshots/bert_interface.png) | ![AppSec Dashboard](./docs/screenshots/appsec_alerts.png) |
| *Extração bidirecional de entidades clínicas em PDF com persistência em CSV e Agente LangChain.* | *Bloqueio em tempo real de payloads maliciosos (`=HYPERLINK`) via Pydantic.* |

| **3. Módulo Agentic-RAG (Nível 3)** | **4. Pipeline RAG Básico (Nível 1)** |
| :---: | :---: |
| ![Agentic RAG Flow](./docs/screenshots/agentic_rag.png) | ![Basic RAG Chat](./docs/screenshots/basic_rag.png) |
| *Agente decidindo autonomamente quando consultar a base FAISS ou executar ferramentas (Tools).* | *Chatbot com injeção de contexto via embeddings para responder sobre PDFs específicos.* |

---

## 🚀 A Evolução Arquitetural (Módulos)

O laboratório é dividido em 4 diretórios, representando a progressão de complexidade:

1. **`RAG/` (Retrieval-Augmented Generation):** Implementação base de chunking, embeddings de documentos PDF e busca semântica utilizando o banco vetorial **FAISS**. Resolve o problema de alucinação de LLMs fornecendo contexto estático.
2. **`AGENT/` (LLM com Tools):** Introdução à orquestração com **LangChain**. O modelo deixa de ser apenas reativo e passa a acionar *Tools* Python (como consultas dinâmicas em planilhas ou APIs).
3. **`AGENTIC-RAG/` (Híbrido):** Combina os níveis 1 e 2. O Agente avalia a intenção do usuário e decide autonomamente se deve invocar a tool de busca vetorial (RAG) ou usar as ferramentas locais, criando um fluxo de raciocínio complexo.
4. **`BERT/` (O Estado da Arte do Lab):** Pipeline completo para dados clínicos (Prontuários).
   * Substitui a dependência total do LLM por um modelo **BERT (Token Classification)** no HuggingFace para extração determinística de entidades (NER).
   * Ingestão nativa de PDFs (`pypdf`).
   * Camada robusta de **AppSec** com `Pydantic` (bloqueio de CSV Injection, validação de tipos, proteção DoS).

---

## 🛡️ Destaque: Engenharia de Segurança (AppSec)

O Módulo `BERT/` implementa guardrails rígidos de segurança na camada de aplicação, validando todo o tráfego antes de atingir o banco de dados (CSV) ou o LLM:

* **Validação de Schemas:** O `DadosPaciente` herda de `BaseModel` (Pydantic), garantindo que nenhum prontuário seja salvo sem IDADE ou DIAGNÓSTICO. Caso falte, o LLM entra em loop conversacional para solicitar o dado.
* **Prevenção de Indirect Prompt Injection:** Bloqueio de payloads com limite de caracteres na entrada e verificação de *Magic Bytes* (`%PDF-`) no upload de arquivos.
* **Anti-CSV Injection:** Validadores regex interceptam e descartam entradas que iniciam com `=`, `+`, `-` ou `@`, impossibilitando a execução de fórmulas maliciosas.

---

## 🧠 Lições de Engenharia e Avaliação Contínua

A construção deste laboratório exigiu o entendimento prático da arquitetura de IA em produção, englobando modelagem, segurança e avaliação de ponta a ponta:

1. **Defense-in-Depth (AppSec para LLMs):** 
   - LLMs são probabilísticos, o que inviabiliza que segurança dependa exclusivamente de *System Prompts* (vulneráveis a *Prompt Injection*). A solução adotada foi proteger o agente de forma determinística utilizando *whitelists* (Regex), encapsulamento XML, bloqueio de *Magic Bytes* no upload e esquemas rígidos do **Pydantic** antes da escrita no banco.
2. **Trade-offs de Arquitetura (BERT vs LLM):**
   - Utilizar um LLM de 70B ou 120B parâmetros apenas para extrair "Nome" e "Sintomas" de um prontuário é custoso, lento e propenso a alucinação.
   - **Solução:** Delegar a extração determinística para um modelo de *Token Classification* local (**BERT NER** de 512 tokens), deixando o LLM responsável unicamente pelo roteamento (*Agentic RAG*) e conversação.
3. **Avaliação da Tríade do RAG (RAGAS):**
   - Métricas clássicas de similaridade de texto (como BLEU ou F1 Score) falham em RAG. 
   - O projeto foi idealizado para ser avaliado com base em métricas avançadas: **Faithfulness** (o modelo gerou apenas o que estava no contexto?), **Answer Relevance** (a resposta foi útil ao usuário?) e **Context Precision/Recall** (o FAISS recuperou chunks relevantes sem ruído?).
   - A avaliação moderna requer *LLM-as-a-Judge* e comparações em pares (*Pairwise Comparison* com *Chain-of-Thought*) contra *Evaluation Datasets* contendo exemplos adversariais.

---

## 🏗️ System Architecture

```text
RAG-AGENTS-LAB/
├── requirements.txt           # Dependências unificadas do laboratório
├── .env                       # (Ignorado no Git) Chaves de API (Groq)
├── RAG/                       # Nível 1: Vector Database & Contexto Estático
│   ├── app.py
│   └── rag.py
├── AGENT/                     # Nível 2: Orquestração de Ferramentas
│   ├── app.py
│   └── agent.py
├── AGENTIC-RAG/               # Nível 3: Raciocínio Híbrido (RAG + Tools)
│   ├── app.py
│   ├── rag.py
│   └── agent.py
└── BERT/                      # Nível 4: NER, NLP Híbrido, AppSec e Ingestão de PDF
    ├── app.py                 # Interface Streamlit com painel de segurança e File Uploader
    ├── agent.py               # Agente Groq + Tools de Planilha + Schemas Pydantic
    ├── extrator_ner.py        # Pipeline HuggingFace (monilouise/ner_pt_br) + Regex
    └── README.md              # Documentação específica do módulo
```

---

## ⚡ Quick Start (Como Executar)

### Pré-requisitos
* Python **3.10+**
* Git

### 1. Clonar e Instalar Dependências

```bash
git clone https://github.com/thuliobandeira402/RAG-AGENTS-LAB.git
cd RAG-AGENTS-LAB

# Crie e ative seu ambiente virtual (opcional, mas recomendado)
python -m venv venv
source venv/bin/activate  # Linux/macOS
# .\venv\Scripts\activate # Windows

# Instalar a stack completa
pip install -r requirements.txt
```

### 2. Configurar a Variável de Ambiente

Crie um arquivo `.env` na raiz do projeto contendo sua chave de API:

```env
GROQ_API_KEY="gsk_sua_chave_da_groq_aqui"
```

### 3. Rodar a Aplicação (Módulo Final - BERT)

```bash
streamlit run BERT/app.py
```

*Na primeira execução do módulo BERT, a biblioteca `transformers` fará o download automático do modelo pré-treinado (`~400MB`).*

---

## 👨‍💻 Autor

Desenvolvido por **Thúlio Bandeira** como um laboratório de estudos em NLP, AppSec e orquestração de IA.
