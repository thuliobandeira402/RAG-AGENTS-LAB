# Implementação de Agente Autônomo Seguro com LangChain, LangGraph, Groq, Pydantic e Streamlit

Guia prático e registro técnico da implementação de um **Agente Autônomo de Gestão de Prontuários Médicos** em Python, utilizando a arquitetura moderna baseada em grafos (`create_agent` / LangGraph), *Tool Calling* via API do Groq, validação estrita de dados com Pydantic v2, camadas determinísticas de **Segurança de Aplicações (AppSec / Hardening)** e interface web interativa com Streamlit.

![Red Team Playground e Monitor AppSec](../docs/screenshots/appsec_alerts.png)
*> Red Team Playground demonstrando o bloqueio ativo de ataques de CSV Injection e tentativas de exfiltração de dados.*

---

## Visão Geral da Arquitetura

Diferente de um pipeline estático, o agente opera em um ciclo **ReAct** (*Reasoning + Acting*) gerenciado por um grafo de estados (*StateGraph*). Ele avalia a entrada do usuário, consulta a memória da conversa, decide autonomamente se precisa acionar uma ferramenta (`@tool`) e passa todas as interações por camadas determinísticas de segurança antes de ler ou gravar no CSV.

```text
[Entrada do Usuário (CLI ou Streamlit - app.py)]
        │
        ▼  Trava Anti-DoS (máx. 1.000 caracteres)
[conversar_com_agente()] ◄─── Memória (chat_history: janela deslizante de 10 msgs)
        │
        ▼  LangGraph: create_agent (recursion_limit=10)
[LLM: ChatGroq (openai/gpt-oss-120b)]
        │
        ├──► Dados incompletos ou conversa geral ──► [Resposta Direta ao Usuário]
        │
        ├──► Tool: salvar_na_planilha()
        │       └──► Pydantic v2 (DadosPaciente)
        │               ├──► Regex Whitelist no nome (anti-CSV Injection)
        │               └──► Bloqueio de prefixos (=, +, -, @, \t, \r)
        │                       └──► Append em [pacientes.csv]
        │
        └──► Tool: consultar_planilha()
                └──► Trava Anti-Dump (mín. 3 chars + .head(3))
                        └──► Leitura segura em [pacientes.csv]
```

---

## Stack Utilizada

- **Orquestração e Motor de Grafos:** `langchain`, `langchain-core`, `langgraph` (`create_agent`)
- **Provedor LLM:** `langchain-openai` (`ChatOpenAI` apontando para o endpoint da API do Groq)
- **Validação de Schema e Hardening:** `pydantic` (v2 com `BaseModel`, `Field` e `@field_validator`) + `re` (Regex)
- **Persistência de Dados:** `pandas` (leitura e gravação em `pacientes.csv`)
- **Interface Web e Red Team Playground:** `streamlit`
- **Gerenciamento de Segredos:** `python-dotenv`

---

## Tomadas de Decisão e Trade-offs

A construção deste agente autônomo envolveu escolhas arquiteturais focadas em segurança, controle de fluxo e modernização do ecossistema LangChain, com as seguintes justificativas e limitações:

* **LangGraph vs. AgentExecutor (Legado)**
  * **Decisão:** Uso do `langgraph` (`create_agent`) em vez do tradicional `AgentExecutor`.
  * **Justificativa:** O `AgentExecutor` foi descontinuado no LangChain v0.2. O uso de grafos de estado (LangGraph) oferece controle granular sobre loops de execução e maior observabilidade do ciclo ReAct.
  * **Trade-off:** Curva de aprendizado inicial maior para entender a estrutura de nós e arestas (*nodes/edges*) em relação à antiga cadeia linear.
* **Validação Determinística (Pydantic) vs. Prompting**
  * **Decisão:** Implementação de regras de segurança via `@field_validator` (Pydantic v2) nas ferramentas, em vez de pedir ao LLM no *System Prompt* para não injetar comandos.
  * **Justificativa:** LLMs são probabilísticos. Solicitar segurança via prompt abre brechas para *Prompt Injection*. O Pydantic garante de forma estrita (determinística) o bloqueio de caracteres nocivos (como `=` e `+`) antes de tocar no disco.
  * **Trade-off:** Maior rigidez. Nomes legítimos que possuam caracteres fora da Regex (ex: certos símbolos estrangeiros) seriam bloqueados pelo sistema até a regra ser atualizada.
* **Controle de Memória por Janela Deslizante**
  * **Decisão:** Retenção das últimas 10 mensagens na memória através do slice de array (`del chat_history[:-10]`).
  * **Justificativa:** Evita o *Context Bloat* (estouro do limite de tokens) e a escalada de custos na API, garantindo que o agente se lembre do contexto imediato sem carregar o histórico de uma sessão inteira.
  * **Trade-off:** O agente perde a capacidade de recordar informações discutidas no início de conversas muito longas.
* **Limitação Arquitetural (O porquê do Nível 3)**
  * **Decisão:** O agente está restrito a consultar e modificar dados estruturados na planilha `pacientes.csv`.
  * **Limitação:** Ele não tem acesso a protocolos médicos complexos em PDFs (dados não estruturados). Para cruzar o sintoma da planilha com um tratamento num documento externo, é necessária uma arquitetura **Agentic-RAG** (Nível 3), fundindo o FAISS (Nível 1) como uma ferramenta dentro deste Grafo (Nível 2).
* **Persistência Estruturada em CSV Local vs. Banco de Dados**
  * **Decisão:** Armazenamento dos prontuários em arquivo plano (`pacientes.csv`) via `pandas`.
  * **Justificativa:** Elimina a necessidade de provisionar um banco relacional no laboratório e permite exibição imediata na interface Streamlit.
  * **Trade-off:** Não suporta escrita concorrente e expõe a aplicação ao vetor de *CSV / Formula Injection* (`=`, `+`), exigindo a sanitização determinística que foi implementada via Pydantic.
---

## Estrutura do Projeto

```text
AGENT/
├── .env                 # Chave de API do Groq (não versionado)
├── .gitignore           # Ignora .env, pacientes.csv e caches do Python
├── agent.py             # Núcleo do agente, ferramentas (@tool), memória e travas de segurança
├── app.py               # Interface web em Streamlit + Red Team Playground
├── pacientes.csv        # Base de prontuários gerada automaticamente
└── README.md            # Documentação e guia de revisão
```

---

## Passo a Passo de Configuração e Execução

### 1. Instalação das Dependências

Instale os pacotes necessários para a arquitetura moderna do LangChain com LangGraph, manipulação de dados e interface gráfica:

```bash
pip install langchain langchain-core langchain-openai langgraph pydantic pandas python-dotenv streamlit
```

### 2. Configuração de Variáveis de Ambiente

Crie um arquivo `.env` com a sua chave da API do Groq:

```env
GROQ_API_KEY="gsk_sua_chave_aqui"
```

Garanta que o `.gitignore` bloqueie o envio de credenciais e dados locais para o GitHub.

### 3. Etapas da Implementação no Código (`agent.py`)

1. **Validação Estrita e Anti-CSV Injection (`DadosPaciente`):** Uso do Pydantic v2 com `Field` e `@field_validator` determinísticos. O nome aceita apenas letras e espaços via Regex, enquanto campos de texto bloqueiam prefixos de fórmula (`=`, `+`, `-`, `@`, `\t`, `\r`) para evitar execução de comandos no Excel.
2. **Ferramentas Modulares (`@tool`):**
  - `salvar_na_planilha`: Vinculada ao schema `DadosPaciente`. Só realiza o *append* no CSV após validação estrita.
  - `consultar_planilha`: Exige no mínimo **3 caracteres** na query e limita o retorno com `.head(3)` para impedir extração total (*dump*) da tabela.
3. **LLM e Grafo de Estados (`create_agent`):** Instanciação apontando para a API do Groq com o modelo `openai/gpt-oss-120b`. O agente é compilado via `create_agent`, controlando o roteamento lógico.
4. **Memória e Proteção contra DoS (`conversar_com_agente`):**
  - Bloqueia entradas maiores que **1.000 caracteres**.
  - Passa `recursion_limit=10` para impedir loops infinitos entre raciocínio e ferramenta.
  - Mantém o contexto limitando a lista `chat_history`.

### 4. Interface Gráfica e Red Team Playground (`app.py`)

Para facilitar os testes práticos, foi adicionada uma interface em **Streamlit** *(onde toda a segurança real reside no `agent.py`, e o `app.py` faz apenas exibição e telemetria)*:

- **Chat Interativo:** Conectado à função `conversar_com_agente()`.
- **Tabela em Tempo Real:** Exibe o conteúdo atualizado de `pacientes.csv`.
- **Red Team Playground:** Disparo de vetores reais de ataque com um clique (*CSV Injection*, *Dump Total*, *Payload Gigante*).
- **Monitor de AppSec:** Painel visual registrando as tentativas interceptadas.

Para iniciar a interface no navegador (`http://localhost:8501`), execute a partir da raiz:

```bash
streamlit run AGENT/app.py
```

---

## Segurança e Hardening (AppSec / OWASP LLM)

A estratégia baseou-se em **Defesa em Profundidade (*Defense-in-Depth*)**, assumindo que o LLM não é confiável para auto-policiamento:

| Vetor de Ataque / Risco | Cenário Explorável | Controle Determinístico Aplicado (`agent.py`) |
| :--- | :--- | :--- |
| **CSV / Formula Injection** | Payloads como `=cmd\|' /C calc'!A0` para execução de comandos ao abrir `.csv` no Excel. | `@field_validator` no Pydantic v2 com bloqueio de prefixos e *whitelist* de nomes. |
| **Dump / Exfiltração de Dados** | Busca genérica retornando 100% dos prontuários cadastrados. | Exigência de no mínimo 3 caracteres na query + paginação com `.head(3)`. |
| **DoS / Consumo Ilimitado** | Envio de textos gigantes ou loops infinitos de ferramentas. | Limite de 1.000 caracteres + `recursion_limit=10` no grafo. |
| **Estouro de Contexto** | Acúmulo infinito de mensagens degradando custo e latência. | Janela deslizante limitando o histórico às últimas 10 interações. |
| **Bypass de Interface** | Burla das travas front-end enviando requisições diretas via CLI. | A segurança opera na camada de backend/ferramenta (`agent.py`). |

---

## Troubleshooting e Lições Aprendidas

| Problema / Sintoma | Causa Raiz | Solução Aplicada |
| :--- | :--- | :--- |
| `ImportError: cannot import name 'create_tool_calling_agent'` | Arquitetura legada movida para `langchain-classic`. | Migração para a API baseada em grafos: `from langgraph.prebuilt import create_agent`. |
| `OpenAIInvalidRequestError (400): 'messages.0.content'` | Vírgula sobrando que transformou o *System Prompt* em uma tupla. | Correção sintática enviando uma string pura ao inicializar o agente. |
| `OpenAIModelNotFoundError (404)` no Groq | Catálogo atualizado e ID antigo (`llama-3.3-70b-versatile`) indisponível no SDK da OpenAI local. | Troca para a rota `openai/gpt-oss-120b` compatível com o endpoint `/openai/v1`. |
| Agente vulnerável a *Prompt Injection* e *CSV Injection* | Confiança exclusiva em restrições descritas no prompt textual. | Abandono da segurança baseada em prompt em favor de validação estrita (Regex/Pydantic) nas `@tool`. |

---

## Próximos Passos da Trilha de Estudos

- [x] **Etapa 1 — RAG Básico + Interface:** Leitura de PDF, chunking, embeddings, FAISS, geração fundamentada e interface.
- [x] **Etapa 2 — Agentes + AppSec:** Criação de *tools*, migração para LangGraph, validação com Pydantic v2, hardening e Red Team Playground.
- [ ] **Etapa 3 — Agentic-RAG:** Encapsular o índice vetorial (FAISS) como uma `@tool` para que o agente decida dinamicamente quando consultar a base documental.
- [ ] **Etapa 4 — NER + Agente (Projeto Final):** Estudo da arquitetura BERT, extração de entidades nomeadas (NER) de prontuários, validação contra *Injection* e consulta via chatbot híbrido.
