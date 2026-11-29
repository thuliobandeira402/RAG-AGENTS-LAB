import re
from transformers import pipeline

pipeline_ner = pipeline("token-classification", model="monilouise/ner_pt_br", aggregation_strategy="simple") # carregar o pipeline ner


def extrair_entidades_prontuario(texto_bruto:str) -> dict:
    texto_bruto = texto_bruto[:4000]  
    entidades = pipeline_ner(texto_bruto[:1800])  # gerar entidades
    nome = ""
    idade = 0
    sintoma = ""
    diagnostico = ""
    for entidade in entidades:
        if entidade["entity_group"] == "PESSOA" and nome == "":
            nome = entidade["word"]

    busca_idade = re.search(r"(\d{1,3})\s*anos", texto_bruto, re.IGNORECASE)
    busca_sintoma = re.search(r"(?:sintomas?|relat[a-z]*)\s*:?\s*([^.,;]+)", texto_bruto, re.IGNORECASE)
    busca_diagnostico = re.search(r"(?:diagn[óo]stico|suspeita)\s*(?:de)?\s*:?\s*([^.,;]+)", texto_bruto, re.IGNORECASE)
    if busca_idade:
        idade = int(busca_idade.group(1))
    if busca_sintoma:
        sintoma = busca_sintoma.group(1).strip()
    if busca_diagnostico:
        diagnostico = busca_diagnostico.group(1).strip()

    dict_prontuario = {
        "nome": nome,
        "idade": idade,
        "sintomas": sintoma,
        "diagnostico": diagnostico
    }
    return dict_prontuario


if __name__ == "__main__":
    prontuario_teste = (
        "O paciente Carlos Eduardo Silva, 42 anos, deu entrada na unidade "
        "relatando febre persistente e dor retro-orbital, com suspeita de dengue."
    )

    resultado = extrair_entidades_prontuario(prontuario_teste)
    print(resultado)
    
    