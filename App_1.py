# Saída estruturada SEMPRE com um schema(pydantic), sempre que precisar de números é recomendado usar saída        estruturada. 

from pydantic import BaseModel, Field
from google import genai
from PIL import Image
import streamlit as st
import json

class Pessoa(BaseModel):
    nome: str
    idade: int
    cidade: str

Tibúrcio = Pessoa(
    nome='Tibúrcio', 
    idade=20, 
    cidade='São Paulo'
)

print(Tibúrcio.nome)
print(Tibúrcio.idade)
print(Tibúrcio.cidade) 

MODEL = "gemini-3.1-flash-lite" #JAMAIS ALTERAR ESSE MODELO, PODE CAUSAR ERROS!!!

class Refeição(BaseModel):
    nome: str = Field(description='Nome da refeição')
    calorias: int = Field(description='Calorias da refeição')
    proteinas: int = Field(description='Proteinas da refeição')
    carboidratos: int = Field(description='Carboidratos da refeição')
    gorduras: int = Field(description='Gorduras da refeição')
    vegetariano: bool = Field(description='Vegetariano da refeição')
    vegano: bool = Field(description='Vegano da refeição')
    glutem: str = Field(description='Glutem da refeição')
    alergênicos: list[str] = Field(description='Alergênicos da refeição')
    tipo_cozinha: str = Field(description='Tipo de cozinha da refeição')
    score_saude: int = Field(description='Score de saúde da refeição (0-10)')
    nota_confianca: int = Field(description='Nota de confiança de 1 até 5 sobre o modelo ter acertado a refeição')


# --- Configuração da Página Streamlit ---
st.set_page_config(page_title="Scanner de Nutrição IA", page_icon="🥗", layout="wide")

# Custom CSS para melhorar a estética dos elementos de métrica e cards
st.markdown("""
    <style>
    div[data-testid="stMetric"] {
        background-color: #1e293b;
        padding: 15px;
        border-radius: 12px;
        border: 1px solid #334155;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
    }
    div[data-testid="stMetric"] label {
        font-size: 0.95rem !important;
        font-weight: 600 !important;
        color: #94a3b8 !important;
    }
    div[data-testid="stMetric"] div[data-testid="stMetricValue"] {
        font-size: 1.8rem !important;
        font-weight: 700 !important;
        color: #f8fafc !important;
    }
    .diet-badge {
        display: inline-block;
        padding: 4px 10px;
        border-radius: 20px;
        font-size: 0.85rem;
        font-weight: 600;
        margin-right: 8px;
        margin-bottom: 8px;
    }
    .badge-true {
        background-color: #065f46;
        color: #34d399;
        border: 1px solid #047857;
    }
    .badge-false {
        background-color: #7f1d1d;
        color: #fca5a5;
        border: 1px solid #b91c1c;
    }
    .card-info {
        background-color: #1e293b;
        padding: 20px;
        border-radius: 12px;
        border: 1px solid #334155;
        margin-top: 15px;
    }
    </style>
""", unsafe_allow_html=True)

st.title("🥗 Analisador de papá")
st.markdown("Envie uma foto do seu prato para analisar as informações nutricionais e detalhes instantaneamente usando IA.")

# --- Chamada Gemini API ---
api_key = st.secrets["GOOGLE_API_KEY"]
client = genai.Client(api_key=api_key)

col1, col2 = st.columns([1, 1.2], gap="large")

if 'last_active' not in st.session_state:
    st.session_state.last_active = None

imagem = None

with col1:
    tab1, tab2 = st.tabs(["📸 Capturar Foto", "📁 Upload de Arquivo"])
    
    with tab1:
        st.subheader("Tirar Foto com a Câmera")
        camera_file = st.camera_input("Tire uma foto do seu prato", key="camera_input")
        if camera_file is not None:
            st.session_state.last_active = 'camera'
            
    with tab2:
        st.subheader("Carregar Foto Existente")
        uploaded_file = st.file_uploader(
            "Escolha uma imagem do seu prato...", 
            type=["jpg", "png", "webp", "jpeg"],
            help="Selecione um arquivo de imagem nos formatos JPG, PNG ou WEBP",
            key="file_uploader"
        )
        if uploaded_file is not None:
            st.session_state.last_active = 'upload'
            
    # Determinar qual imagem exibir/processar
    if st.session_state.last_active == 'camera' and camera_file is not None:
        imagem = Image.open(camera_file)
    elif st.session_state.last_active == 'upload' and uploaded_file is not None:
        imagem = Image.open(uploaded_file)
    elif camera_file is not None:
        imagem = Image.open(camera_file)
    elif uploaded_file is not None:
        imagem = Image.open(uploaded_file)

    if imagem is None:
        st.info("💡 Por favor, tire uma foto ou faça o upload de uma imagem para iniciar a análise nutricional.")

with col2:
    if imagem is not None:
        st.subheader("📊 Análise Nutricional")
        
        with st.spinner("Analisando a imagem com Gemini..."):
            try:
                resposta = client.models.generate_content(
                    model=MODEL,
                    contents=[
                        imagem,
                        "Extraia os dados nutricionais e informações desta refeição conforme o schema fornecido."
                    ],
                    config={
                        "response_mime_type": "application/json",
                        "response_schema": Refeição,
                    },
                )
                
                # Conversão segura do JSON retornado pelo Gemini
                dados_refeicao = json.loads(resposta.text)
                
                # Exibição do Nome do Prato e Tipo de Cozinha
                nome_prato = dados_refeicao.get("nome", "Prato Analisado").title()
                tipo_cozinha = dados_refeicao.get("tipo_cozinha", "Não especificado").title()
                
                st.markdown(f"### {nome_prato}")
                st.markdown(f"🍳 **Tipo de Cozinha:** {tipo_cozinha}")
                st.markdown("---")
                
                # Exibição das métricas nutricionais em colunas
                m_col1, m_col2 = st.columns(2)
                with m_col1:
                    st.metric(label="⚡ Calorias", value=f"{dados_refeicao.get('calorias')} kcal")
                with m_col2:
                    st.metric(label="🎯 Score de Saúde", value=f"{dados_refeicao.get('score_saude')} / 10")
                
                st.write("") # Espaçamento
                
                m_col3, m_col4, m_col5 = st.columns(3)
                with m_col3:
                    st.metric(label="💪 Proteínas", value=f"{dados_refeicao.get('proteinas')}g")
                with m_col4:
                    st.metric(label="🍞 Carboidratos", value=f"{dados_refeicao.get('carboidratos')}g")
                with m_col5:
                    st.metric(label="🥑 Gorduras", value=f"{dados_refeicao.get('gorduras')}g")
                
                # Detalhes dietéticos e alergênicos estruturados
                st.markdown("#### 🌾 Preferências & Restrições")
                
                # Tags de dieta usando HTML customizado
                vegetariano = dados_refeicao.get("vegetariano", False)
                vegano = dados_refeicao.get("vegano", False)
                
                badge_veg = f'<span class="diet-badge badge-true">🟢 Vegetariano</span>' if vegetariano else f'<span class="diet-badge badge-false">⚪ Não Vegetariano</span>'
                badge_vegan = f'<span class="diet-badge badge-true">🌱 Vegano</span>' if vegano else f'<span class="diet-badge badge-false">⚪ Não Vegano</span>'
                
                st.markdown(f"{badge_veg} {badge_vegan}", unsafe_allow_html=True)
                
                # Demais informações num card estilizado
                gluten = dados_refeicao.get("glutem", "Não especificado")
                alergicos = dados_refeicao.get("alergênicos", [])
                alergicos_str = ", ".join(alergicos) if alergicos else "Nenhum detectado"
                
                card_content = f"""
                <div class="card-info">
                    <p style="margin: 0 0 8px 0; color: #cbd5e1;">🌾 <strong>Contém Glúten?</strong> {gluten}</p>
                    <p style="margin: 0; color: #cbd5e1;">⚠️ <strong>Alergênicos identificados:</strong> <span style="color: #f87171; font-weight: 500;">{alergicos_str}</span></p>
                </div>
                """
                st.markdown(card_content, unsafe_allow_html=True)
                
            except Exception as e:
                st.error(f"Ocorreu um erro ao analisar a imagem: {e}")
    else:
        st.write("Aguardando captura ou upload da imagem para exibir a análise.")






















