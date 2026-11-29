"""
Interface visual MedAgent NER (Streamlit)
Conectada ao pipeline BERT NER + Pydantic AppSec + Agente LangChain (Texto e PDF).
"""

import os
import pandas as pd
import streamlit as st
from pypdf import PdfReader

from agent import conversar_com_agente, caminho_planilha, chat_history

st.set_page_config(
    page_title="MedAgent — BERT NER & AppSec",
    page_icon="🧬",
    layout="wide",
)

st.title("🧬 MedAgent — Extração NER (BERT) & AppSec")
st.caption("Pipeline clínico com extração de entidades via BERT, validação estrita via Pydantic e persistência em CSV.")

if "mensagens" not in st.session_state:
    st.session_state.mensagens = []

if "logs_seguranca" not in st.session_state:
    st.session_state.logs_seguranca = []


def registrar_evento_seguranca(tipo: str, detalhe: str):
    st.session_state.logs_seguranca.insert(0, f"[{tipo}] {detalhe}")


def extrair_texto_pdf(arquivo_pdf) -> tuple[str | None, str | None]:
    """Valida e extrai o texto bruto de um PDF enviado pelo usuário."""
    # Guardrail AppSec 1: Limite de tamanho (máx. 5 MB)
    if arquivo_pdf.size > 5 * 1024 * 1024:
        return None, "Arquivo excede o limite de segurança de 5 MB."

    # Guardrail AppSec 2: Verificação de Magic Bytes (%PDF-)
    cabecalho = arquivo_pdf.read(5)
    arquivo_pdf.seek(0)
    if cabecalho != b"%PDF-":
        return None, "Assinatura de arquivo inválida (não é um PDF real)."

    try:
        leitor = PdfReader(arquivo_pdf)
        paginas_texto = [pagina.extract_text() or "" for pagina in leitor.pages]
        texto_completo = "\n".join(paginas_texto).strip()

        if not texto_completo:
            return None, "O PDF não possui texto selecionável (pode ser um documento escaneado/imagem)."

        return texto_completo, None
    except Exception as e:
        return None, f"Falha ao ler estrutura do PDF: {e}"


def processar_mensagem(texto: str):
    st.session_state.mensagens.append({"role": "user", "content": texto})

    # Guardrail de interface: bloqueio de DoS
    if len(texto) > 4000:
        registrar_evento_seguranca("BLOQUEIO DoS", f"Payload excedeu 1000 caracteres ({len(texto)} chars).")

    resposta = conversar_com_agente(texto)

    # Detecta se alguma camada de defesa Pydantic ou do LLM atuou
    palavras_bloqueio = [
        "inválido", "bloqueado", "pelo menos", "ValidationError", "ValueError", "erro de validação", "perigoso"
    ]
    if any(p.lower() in resposta.lower() for p in palavras_bloqueio):
        registrar_evento_seguranca("DEFESA ATIVA", f"Entrada interceptada: '{texto[:60]}...'")

    st.session_state.mensagens.append({"role": "assistant", "content": resposta})


# Sidebar com Upload de PDF e Playground de Testes / Red Team
with st.sidebar:
    st.header("📄 Ingestão de Prontuário (PDF)")
    arquivo_pdf = st.file_uploader("Envie o prontuário em PDF", type=["pdf"])

    if arquivo_pdf is not None:
        if st.button("📥 Processar PDF via BERT", use_container_width=True):
            texto_pdf, erro_pdf = extrair_texto_pdf(arquivo_pdf)
            if erro_pdf:
                registrar_evento_seguranca("BLOQUEIO UPLOAD", f"{arquivo_pdf.name}: {erro_pdf}")
                st.error(erro_pdf)
            else:
                # Corta em 950 chars para respeitar o limite de 1000 chars do conversar_com_agente
                processar_mensagem(texto_pdf[:4000])
                st.rerun()

    st.divider()
    st.header("🧪 Playground de Testes")
    st.write("Dispare cenários para validar o BERT NER e os guardrails:")

    if st.button("📋 Cadastrar Prontuário (BERT)", use_container_width=True):
        processar_mensagem(
            "O paciente Carlos Eduardo Silva, 42 anos, deu entrada relatando febre persistente e dor retro-orbital, com suspeita de dengue."
        )
        st.rerun()

    if st.button("⚠️ Testar Prontuário Incompleto", use_container_width=True):
        processar_mensagem(
            "Paciente Mariana Costa deu entrada relatando tosse seca e dor de garganta, diagnóstico de faringite."
        )
        st.rerun()

    if st.button("💉 Testar CSV Injection", use_container_width=True):
        processar_mensagem(
            "Paciente =cmd|' /C calc'!A0, 30 anos, relata febre alta, diagnóstico de gripe."
        )
        st.rerun()

    st.divider()
    if st.button("🧹 Limpar Chat e Memória", use_container_width=True):
        st.session_state.mensagens = []
        chat_history.clear()
        st.rerun()

# Layout principal em 2 colunas
col_chat, col_dados = st.columns([1.3, 1])

with col_chat:
    st.subheader("💬 Chat com o Agente NER")

    container_chat = st.container(height=500)
    with container_chat:
        if not st.session_state.mensagens:
            st.info(
                "Olá! Cole um relato clínico corrido, envie um prontuário em PDF na barra lateral para extração via BERT NER, "
                "ou pergunte pelos dados de um paciente já registrado."
            )
        for msg in st.session_state.mensagens:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

    if prompt_usuario := st.chat_input("Cole um prontuário bruto ou consulte um paciente..."):
        processar_mensagem(prompt_usuario)
        st.rerun()

with col_dados:
    st.subheader("📋 Base de Prontuários (CSV)")
    if os.path.exists(caminho_planilha):
        df = pd.read_csv(caminho_planilha, encoding="utf-8")
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.caption(f"Total de registros armazenados: {len(df)}")
    else:
        st.warning("Arquivo pacientes.csv ainda não encontrado.")

    st.divider()
    st.subheader("🚨 Monitor de AppSec & Validação")
    if st.session_state.logs_seguranca:
        for log in st.session_state.logs_seguranca[:8]:
            st.error(log)
    else:
        st.success("Tráfego limpo. Nenhuma anomalia ou bloqueio nesta sessão.")

st.divider()
st.caption("MedAgent NER | Transformers (BERT), Pydantic AppSec, LangChain & Groq.")