# Implementação de Pipeline Híbrido com BERT NER, Agentes e AppSec

Guia prático e registro técnico da implementação do **Nível 4** do laboratório `RAG-AGENTS-LAB`. Este módulo introduz uma arquitetura híbrida de automação clínica, combinando reconhecimento de entidades nomeadas (**NER** via arquitetura **BERT**) para extração determinística, orquestração conversacional com agentes LangChain e validação estrita na borda (AppSec) para garantir o cadastro seguro de prontuários médicos.

![Interface BERT NER e Agente](../docs/screenshots/bert_interface.png)
*> Extração de entidades locais via BERT atuando em conjunto com o agente LLM e validações Pydantic.*

---

## Visão Geral da Arquitetura

Diferente de abordagens que delegam toda a extração de dados estruturados a um LLM generativo (sujeito a alucinações), este pipeline utiliza um modelo **BERT** especializado em NLP como uma camada determinística antes da validação do Pydantic e da persistência de dados.

```text
┌───────────────────────────┐
│  Entrada do Usuário       │
│  (Texto Livre ou PDF)     │
└─────────────┬─────────────┘
              │  (Validação de Tamanho + Magic Bytes %PDF- + pypdf)
              ▼
┌───────────────────────────┐
│  Agente LLM (LangChain)   │
│  Roteamento de Tools      │
└──────┬─────────────┬──────┘
       │             │
       │ (Cadastro)  │ (Consulta)
       ▼             ▼
┌────────────────┐  ┌─────────────────────────┐
│ extrator_ner.py│  │ consultar_planilha()    │
│ BERT NER +     │  │ Busca Case-Insensitive  │
│ Regex Clínico  │  │ em pacientes.csv        │
└───────┬────────┘  └─────────────────────────┘
        │
        ▼
┌───────────────────────────┐
│  Camada AppSec (Pydantic) │
│  • Campos Obrigatórios    │
│  • Regex Anti-Injection   │
└─────────────┬─────────────┘
              │ (Aprovado)
              ▼
┌───────────────────────────┐
│  Persistência (CSV)       │
│  pacientes.csv (UTF-8)    │
└───────────────────────────┘
```

---

## Stack Utilizada

- **Modelagem NLP (NER):** `transformers` (modelo `monilouise/ner_pt_br` via Hugging Face)
- **Orquestração de Agentes:** `langchain`, `langchain-core`
- **Provedor LLM Conversacional:** `langchain-openai` (API Groq)
- **Leitura e Validação de Arquivos:** `pypdf`, validação de binários nativa do Python
- **Validação de Schema e AppSec:** `pydantic` (v2), `re` (Regex)
- **Manipulação de Dados:** `pandas`
- **Interface Web:** `streamlit`

---

## Tomadas de Decisão e Trade-offs

O Nível 4 exigiu decisões arquiteturais para equilibrar a previsibilidade de modelos discriminativos clássicos (BERT) com a flexibilidade dos LLMs generativos:

* **Extração Determinística (BERT) vs. Generativa (LLM)**
  * **Decisão:** Uso do modelo pré-treinado `monilouise/ner_pt_br` (`token-classification`) aliado a Regex clínico para extrair entidades estruturadas em vez de usar o LLM Groq.
  * **Justificativa:** O BERT é focado em classificação e não "inventa" dados (Zero Alucinação para a extração). O LLM atua apenas na orquestração e na comunicação com o usuário.
  * **Trade-off:** Limite arquitetural rigoroso. O BERT processa no máximo 512 tokens por vez. Exigiu a criação de um recorte (slice) limitando a string enviada ao modelo em `[:1800]` caracteres, sacrificando o final de prontuários excessivamente longos.
* **Validação na Borda (Magic Bytes)**
  * **Decisão:** Inspecionar os 5 primeiros bytes do upload (`%PDF-`) e impor um limite de tamanho.
  * **Justificativa:** Confiar apenas na extensão `.pdf` permite ataques de *File Upload* com arquivos maliciosos mascarados.
  * **Trade-off:** Adiciona uma etapa extra de processamento (overhead) antes de entregar o arquivo ao `pypdf`.
* **Recuperação de Erros de Schema Pydantic**
  * **Decisão:** Permitir que o `ValidationError` gerado por prontuários incompletos suba até o agente.
  * **Justificativa:** Se a extração via BERT não encontrar a idade do paciente no PDF, o Pydantic bloqueia o cadastro. O LLM, recebendo o erro, pede *apenas* a informação faltante ao usuário de forma interativa, garantindo integridade de dados.
* **Persistência em CSV Local vs. Banco de Dados Relacional**
  * **Decisão:** Armazenamento dos prontuários em arquivo plano (`pacientes.csv`) manipulado via `pandas`.
  * **Justificativa:** Elimina a necessidade de provisionar e manter um banco de dados externo (como PostgreSQL ou SQLite) no ambiente de laboratório, permitindo visualização instantânea dos registros na interface Streamlit.
  * **Trade-off:** Não suporta escrita concorrente (múltiplas requisições simultâneas podem corromper o arquivo) e expõe a aplicação ao vetor de *CSV / Formula Injection* (`=`, `+`, `-`, `@`), exigindo sanitização determinística via Pydantic antes de gravar em disco.
---

## Estrutura do Projeto

```text
BERT/
├── .env                 # Chave de API do Groq (não versionado)
├── .gitignore           # Ignora .env, csv e downloads de modelos locais
├── extrator_ner.py      # Carregamento do modelo BERT, pipeline NLP e filtros Regex
├── agent.py             # Agente orquestrador, Tools e Schemas Pydantic AppSec
├── app.py               # Interface Streamlit, upload seguro de arquivos e Red Team
├── pacientes.csv        # Tabela de persistência de prontuários
└── README.md            # Documentação técnica e guia de revisão
```

---

## Passo a Passo de Configuração e Execução

### 1. Pré-requisitos e Instalação

A partir da pasta raiz do repositório, instale as dependências (que agora incluem bibliotecas de Deep Learning):

```bash
pip install -r requirements.txt
```

### 2. Configuração de Variáveis de Ambiente

Crie um arquivo `.env` na pasta `BERT/` (ou na raiz do repositório) contendo sua chave da Groq:

```env
GROQ_API_KEY="gsk_sua_chave_aqui"
```

### 3. Inicialização e Download do Modelo

Ainda na raiz do projeto (`RAG-AGENTS-LAB`), execute o Streamlit:

```bash
streamlit run BERT/app.py
```
*(Atenção: Na primeira execução, a biblioteca `transformers` fará o download automático dos pesos do modelo `monilouise/ner_pt_br`, o que pode levar alguns minutos dependendo da sua conexão.)*

---

## Segurança e Hardening (AppSec / OWASP LLM)

A validação rigorosa de entrada na aplicação (AppSec) foi priorizada neste módulo:

| Vetor de Ataque / Risco | Cenário Explorável | Controle Determinístico Aplicado |
| :--- | :--- | :--- |
| **Bypass de Upload de Arquivo** | Envio de um executável ou script renomeado como `.pdf`. | Inspeção binária de *Magic Bytes* buscando o cabeçalho `%PDF-`. |
| **Denial of Service (DoS)** | Envio de PDFs gigantescos para travar a memória ou exaurir a API. | Limite estrito de **5 MB** no upload preventivo do Streamlit (`app.py`). |
| **Estouro de Contexto (Context Bloat)** | Colapso do processador do BERT ao receber mais de 512 tokens. | Limitação de payload de entrada `<= 4000` caracteres e recorte de janela do texto bruto para `[:1800]` antes de chegar ao BERT. |
| **CSV / Formula Injection** | Injeção de `=` ou `@` no nome ou diagnóstico do prontuário via PDF malicioso. | Validação unificada no Pydantic (`validar_nome` e anti-prefixos), bloqueando payloads antes da função de persistência. |
| **Envenenamento de Base (Alucinação)** | LLM inventar uma idade genérica caso ela não exista no PDF. | Ferramenta só grava dados completos via schema Pydantic. Erros de validação viram perguntas corretivas ao usuário no chat. |

---

## Próximos Passos da Trilha de Estudos

- [x] **Etapa 1 — RAG Básico:** Arquitetura vetorial, FAISS e Streamlit.
- [x] **Etapa 2 — Agentes + AppSec:** LangGraph, Tools, Pydantic v2 e Red Team.
- [x] **Etapa 3 — Agentic-RAG:** Raciocínio multi-hop e hardening contra injeção em banco vetorial.
- [x] **Etapa 4 — NER + Agente (Concluído):** Arquitetura híbrida com modelos Transformer clássicos (BERT), validação na borda (*Magic Bytes*) e interceptação inteligente de erros.
