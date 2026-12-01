# Implementação de RAG (Retrieval-Augmented Generation) com LangChain, FAISS, Groq e Streamlit

Guia prático e registro técnico da implementação de um pipeline de **RAG (*Retrieval-Augmented Generation*)** em Python, utilizando leitura de documentos PDF, quebra semântica em trechos (*chunking*), embeddings multilíngues locais, busca vetorial com **FAISS**, geração de respostas fundamentadas via **Groq** e interface web interativa com **Streamlit**.

![Interface RAG Básico](../docs/screenshots/basic_rag.png)
*> Chatbot com injeção de contexto via embeddings para responder sobre PDFs específicos.*

---

## Visão Geral da Arquitetura

O pipeline segue o fluxo clássico de RAG dividido em duas fases principais: **Indexação** (preparação da base vetorial) e **Recuperação + Geração** (consulta em tempo de execução via interface web).

```text
[PDF (musicas.pdf)]
        │
        ▼  PyMuPDFLoader
[Texto Extraído]
        │
        ▼  RecursiveCharacterTextSplitter (chunk_size=500, overlap=100)
[Chunks Semânticos]
        │
        ▼  HuggingFaceEmbeddings (paraphrase-multilingual-MiniLM-L12-v2)
[Vetores Numéricos]
        │
        ▼  FAISS (Vector Store)
[Índice Vetorial] ◄─── Pergunta do Usuário no Streamlit (app.py)
        │
        ▼  Retriever (top k=5)
[Contexto Recuperado] + [Prompt Template]
        │
        ▼  ChatGroq (Llama-3.3-70b-versatile)
[Resposta Fundamentada exibida no Streamlit]
```

---

## Stack Utilizada

- **Orquestração:** `langchain`, `langchain-core`, `langchain-community`
- **Leitura de PDF:** `pymupdf` (`PyMuPDFLoader`)
- **Divisão de Texto (*Chunking*):** `langchain-text-splitters` (`RecursiveCharacterTextSplitter`)
- **Embeddings Locais:** `langchain-huggingface` + `sentence-transformers` (`paraphrase-multilingual-MiniLM-L12-v2`)
- **Banco Vetorial:** `faiss-cpu` (`FAISS`)
- **Provedor LLM:** `langchain-groq` (`ChatGroq`)
- **Interface Web:** `streamlit`
- **Gerenciamento de Segredos:** `python-dotenv`

---

## Tomadas de Decisão e Trade-offs

A construção deste pipeline envolveu escolhas arquiteturais focadas em eficiência, custo e adequação ao idioma, com as seguintes justificativas e limitações mapeadas ao longo do desenvolvimento:

* **Estratégia de Embeddings Locais (Multilíngue)**
  * **Decisão:** Substituição de embeddings em inglês (`all-MiniLM-L6-v2`) ou APIs pagas pelo modelo local `paraphrase-multilingual-MiniLM-L12-v2`.
  * **Justificativa:** Modelos monolíngues falhavam na recuperação ao dar peso a palavras estruturais em português em vez das entidades corretas.
  * **Trade-off:** O processamento local poupa custos de API e garante latência zero na rede, mas consome recursos (CPU/RAM) da máquina que hospeda a aplicação.
* **Motor Vetorial em Memória (FAISS)**
  * **Decisão:** Utilização do FAISS para indexação e busca de similaridade local.
  * **Justificativa:** Ideal para prototipagem rápida e bases documentais menores (como o Dossiê Musical em PDF), evitando a complexidade de configurar bancos de dados vetoriais externos (como Pinecone ou Weaviate).
  * **Trade-off:** Como o índice vive na memória RAM, a base vetorial é volátil e precisa ser recriada a cada execução. Não escalável para produção de larga escala sem implementar persistência em disco.
* **Granularidade do *Chunking***
  * **Decisão:** Redução do `chunk_size` de 1000 para 500, com `overlap=100`, utilizando separadores semânticos customizados (`["\nFaixa ", "\n\n", "\n", " ", ""]`).
  * **Justificativa:** Chunks muito grandes agrupavam múltiplas músicas diferentes no mesmo vetor, diluindo a semântica e confundindo o LLM. A redução forçou blocos específicos por música.
  * **Trade-off:** Exige um aumento no parâmetro `k` (para 5 ou 8) no *retriever* para garantir que contextos divididos não sejam perdidos na geração da resposta.
* **Agilidade de Provedor LLM (OpenRouter ➔ Groq)**
  * **Decisão:** Migração do `ChatOpenAI` (OpenRouter) para o `ChatGroq` (`llama-3.3-70b-versatile`) quando a chave anterior expirou gerando erro 401.
  * **Justificativa:** A abstração do LangChain permitiu trocar o provedor e o modelo alterando apenas duas linhas de código e uma variável de ambiente, garantindo resiliência e inferência em tempo real.
  * **Trade-off:** Embora o Groq ofereça velocidade de inferência (tokens por segundo) ultrarrápida, tiers gratuitos possuem limites estritos de requisições por minuto.
* **Limitação Arquitetural (O porquê do Nível 2 e 3)**
  * **Decisão:** Manter este módulo focado estritamente na extração e resposta baseada em texto.
  * **Limitação:** O sistema é 100% **passivo**. Ele lê e sintetiza, mas é estruturalmente incapaz de consultar sistemas estruturados (como tabelas CSV), executar lógicas em múltiplos saltos (*multi-hop*) ou tomar decisões autônomas, servindo como justificativa direta para a evolução arquitetural rumo ao **Agentic-RAG**.
* **Confiança Cega no Loader de PDF (Vulnerabilidade de Borda)**
  * **Decisão:** Uso direto do `PyMuPDFLoader` para ingerir o documento.
  * **Limitação:** O sistema não valida os *Magic Bytes* do arquivo anexado, assumindo que qualquer arquivo com extensão `.pdf` é seguro. Isso abre brecha para ataques de *File Upload* (arquivos maliciosos renomeados), justificando a implementação de validação binária de borda no Nível 4.
---

## Estrutura do Projeto

```text
RAG/
├── .env                 # Chave de API do Groq (não versionado)
├── .gitignore           # Ignora .env e caches do Python
├── musicas.pdf          # Base de conhecimento em PDF (Dossiê Musical)
├── rag.py               # Script principal do pipeline de RAG (backend/motor)
├── app.py               # Interface web interativa criada com Streamlit
└── README.md            # Documentação e guia de revisão
```

---

## Passo a Passo de Configuração e Execução

### 1. Instalação das Dependências

Devido à modularização das versões recentes do LangChain, os pacotes de comunidade, splitters, provedores e a interface devem ser instalados separadamente:

```powershell
pip install langchain langchain-core langchain-community langchain-text-splitters langchain-huggingface langchain-groq sentence-transformers faiss-cpu pymupdf python-dotenv streamlit
```

### 2. Configuração de Variáveis de Ambiente

Crie um arquivo `.env` na raiz do projeto com a sua chave do Groq:

```env
GROQ_API_KEY="gsk_sua_chave_aqui"
```

Adicione um `.gitignore` para evitar o envio da chave para o GitHub:

```gitignore
.env
__pycache__/
*.pyc
```

### 3. Etapas do Pipeline no Código (`rag.py`)

1. **Carregamento do PDF (`Load`):** O `PyMuPDFLoader` extrai o texto selecionável de cada página do arquivo `musicas.pdf`.
2. **Quebra em Trechos (`Chunking`):** O `RecursiveCharacterTextSplitter` divide o documento usando separadores alinhados à estrutura do texto (`["\nFaixa ", "\n\n", "\n", " ", ""]`), com `chunk_size=500` e `chunk_overlap=100`, evitando misturar blocos distintos no mesmo vetor.
3. **Vetorização (`Embeddings`):** O modelo `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` roda localmente para converter os trechos e as perguntas do usuário em vetores densos com suporte semântico ao português.
4. **Indexação e Busca (`Vector Store` & `Retriever`):** O `FAISS.from_documents()` indexa os vetores em memória e cria um *retriever* configurado com `k=5` para retornar os 5 trechos mais próximos da pergunta.
5. **Prompt e Geração (`Augmentation` & `Generation`):** O `ChatPromptTemplate` injeta os trechos recuperados no contexto e instrui o modelo a responder exclusivamente com base no documento (evitando alucinações). A chamada ao LLM é feita via `ChatGroq`.

### 4. Interface Gráfica com Streamlit (`app.py`)

Para evitar poluição visual no terminal com os logs de `DEBUG` dos *chunks* recuperados, foi construída uma interface web limpa no arquivo `app.py` que importa a função `answer_question` do `rag.py`:

- Recebe a pergunta do usuário em um campo de texto (`st.text_input`).
- Valida entradas vazias (`st.warning`).
- Exibe um indicador de carregamento (`st.spinner`) enquanto o FAISS recupera os trechos e o LLM gera a resposta.
- Apresenta a resposta formatada na tela (`st.success`), mantendo os logs técnicos de `DEBUG` restritos ao terminal do VS Code.

Para iniciar a aplicação no navegador (`http://localhost:8501`), execute a partir do diretório raiz:

```powershell
streamlit run RAG/app.py
```

---

## Troubleshooting e Lições Aprendidas

Durante o desenvolvimento e os testes deste pipeline, foram identificados e resolvidos os seguintes pontos:

| Problema / Sintoma | Causa Raiz | Solução Aplicada |
| :--- | :--- | :--- |
| `ModuleNotFoundError` / imports sublinhados em pacotes LangChain | Separação de pacotes no ecossistema LangChain atual e mudança do `ChatPromptTemplate` para `langchain_core`. | Instalação individual dos pacotes parceiros e atualização do import para `from langchain_core.prompts import ChatPromptTemplate`. |
| `ImportError: pymupdf package not found` | O `PyMuPDFLoader` depende da biblioteca `pymupdf` instalada à parte. | Instalação via `pip install pymupdf`. |
| `AttributeError: 'VectorStoreRetriever' object has no attribute 'get_relevant_documents'` | Métodos legados removidos em favor da interface padrão `Runnable` (LCEL). | Substituição por `retriever.invoke(question)` e `llm.invoke(mensagens)`. |
| Pipeline rodando, mas LLM não encontrava a resposta no PDF | **1.** Embedding em inglês dava peso errado ao PT-BR.<br>**2.** `chunk_size=1000` agrupava dados demais no mesmo vetor. | **1.** Troca para `paraphrase-multilingual-MiniLM-L12-v2`.<br>**2.** Redução para `chunk_size=500` com `k=5` e separador customizado. |
| `Error code: 401 - API key expired` no terminal ao realizar a consulta | A chave configurada para o OpenRouter no `.env` foi revogada ou expirou. | Adaptação do `rag.py` para instanciar o `ChatGroq` em vez do `ChatOpenAI`, utilizando a `GROQ_API_KEY` funcional. |
| `FileNotFoundError: O arquivo musicas.pdf não foi encontrado.` | Execução do Streamlit na raiz (`RAG-AGENTS-LAB`) enquanto o caminho do PDF no script usava string relativa simples (`"musicas.pdf"`). | Uso do `os.path.dirname(__file__)` no `rag.py` para resolver caminhos absolutos baseados no local do script. |

---

## Próximos Passos da Trilha de Estudos

- [x] **Etapa 1 — RAG Básico + Interface:** Leitura de PDF, chunking, embeddings, FAISS, geração fundamentada via Groq e interface em Streamlit.
- [ ] **Etapa 2 — Agentes:** Criação de *tools* e uso de agentes com LangChain e Pydantic.
- [ ] **Etapa 3 — Agentic-RAG:** Agente orquestrado via LangGraph capaz de decidir quando consultar a base vetorial, reformular buscas ou acionar ferramentas externas.
- [ ] **Etapa 4 — NER + Agente (Projeto Final):** Estudo da arquitetura BERT, extração de entidades nomeadas (NER) de prontuários, validação contra *Injection* e consulta via chatbot híbrido.
