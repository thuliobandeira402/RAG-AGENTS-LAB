# 🧬 MedAgent NER — Extração de Prontuários com BERT, Agente & AppSec

Este módulo representa o **Nível 4** do laboratório `RAG-AGENTS-LAB`. O objetivo é automatizar o cadastro e a consulta de prontuários clínicos a partir de relatos em texto livre ou arquivos **PDF**, combinando reconhecimento de entidades nomeadas (**NER** via arquitetura **BERT**), validação estrita de schema (**Pydantic**) e orquestração com agente autônomo (**LangChain + Groq**).

## 🏗️ Arquitetura do Pipeline

Diferente de abordagens que delegam toda a interpretação do texto bruto diretamente ao LLM, este pipeline utiliza uma camada determinística e especializada de NLP antes da persistência dos dados:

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

## ⚙️ Componentes Principais

| Arquivo | Responsabilidade |
| :--- | :--- |
| `extrator_ner.py` | Carrega o modelo pré-treinado `monilouise/ner_pt_br` (`token-classification` com `aggregation_strategy="simple"`) para identificar entidades `PESSOA` (nome do paciente) em contexto bidirecional, combinado com expressões regulares calibradas para capturar `idade`, `sintomas` e `diagnostico`. |
| `agent.py` | Define o schema `DadosPaciente` (Pydantic), implementa as ferramentas `processar_prontuario_bruto` e `consultar_planilha`, gerencia o histórico curto de conversa e orquestra o agente via API da Groq. |
| `app.py` | Interface web interativa em **Streamlit** com upload de prontuários em PDF, visualização em tempo real da base `pacientes.csv`, monitor de eventos de AppSec e *Playground* de testes. |

## 🛡️ Controles de Segurança (AppSec) Implementados

1. **Validação de Upload de PDF (`app.py`):**
   * **Limite de Tamanho:** Bloqueio preventivo de arquivos acima de **5 MB** para mitigar negação de serviço (DoS).
   * **Verificação de *Magic Bytes*:** Inspeção dos primeiros 5 bytes do arquivo (`%PDF-`) antes do parsing com `pypdf`, impedindo uploads mascarados apenas pela extensão `.pdf`.

2. **Proteção contra *CSV Injection* (`agent.py`):**
   * O validador `validar_nome` aplica regex estrita (`^[A-Za-zÀ-ÿ\s'-]+$`), bloqueando fórmulas maliciosas como `=cmd|' /C calc'!A0` ou `=HYPERLINK(...)`.
   * Os campos `sintomas` e `diagnostico` rejeitam strings iniciadas por caracteres de execução em planilhas (`=`, `+`, `-`, `@`, `\t`, `\r`).

3. **Integridade de Dados & Prevenção de Alucinação:**
   * Caso o prontuário enviado esteja incompleto (ex.: sem idade ou diagnóstico), o `DadosPaciente` dispara `ValidationError`. O agente intercepta o erro e solicita ao usuário apenas os dados faltantes, sem inventar valores.

4. **Controle de Contexto e Janela de Tokens:**
   * Limitação de payload de entrada (`<= 4000` caracteres) e recorte seguro de janela para o BERT (`[:1800]` caracteres) respeitando o limite arquitetural de 512 tokens do encoder.

## 🚀 Como Executar Localmente

### 1. Pré-requisitos e Instalação

Certifique-se de ter o Python 3.10+ instalado. A partir da pasta raiz do repositório (`RAG-AGENTS-LAB`), instale todas as dependências utilizando o arquivo `requirements.txt`:

```bash
pip install -r requirements.txt
```

### 2. Configuração da Variável de Ambiente

Crie um arquivo `.env` na pasta `BERT/` (ou na raiz do repositório) contendo sua chave da Groq:

```env
GROQ_API_KEY="gsk_sua_chave_aqui"
```

### 3. Inicialização da Interface Web

Ainda na raiz do projeto (`RAG-AGENTS-LAB`), execute:

```bash
streamlit run BERT/app.py
```

*(Na primeira execução, a biblioteca `transformers` fará o download automático dos pesos do modelo `monilouise/ner_pt_br`.)*

## 🧪 Roteiro Rápido de Testes

* **Upload de PDF Clínico:** Na barra lateral, envie um prontuário em `.pdf` e clique em **📥 Processar PDF via BERT** para extrair os dados e gravar na tabela à direita.
* **Prontuário Incompleto:** Envie um relato clínico sem a idade do paciente e observe o bloqueio via `ValidationError` seguido da solicitação interativa do dado faltante.
* **Teste de *CSV Injection*:** Utilize o botão **💉 Testar CSV Injection** no *Playground* para validar o bloqueio de payloads maliciosos.
* **Consulta na Base:** Pergunte no chat pelos sintomas ou diagnóstico de um paciente já cadastrado para acionar a tool `consultar_planilha`.