import hashlib
import io
import json
import os
import re
import unicodedata

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

# --- CSS Global + Tema Moderno Mesclado (Vermelho + Azul) ---
ESTILO_CSS = """<style>
html { scroll-behavior: smooth; }
html, body, .stApp {
    background-color: #F6F8FC !important;
    background-image:
        radial-gradient(circle at 8% 0%, rgba(217, 30, 42, 0.06) 0%, transparent 36%),
        radial-gradient(circle at 92% 0%, rgba(11, 78, 162, 0.07) 0%, transparent 38%) !important;
    color: #0F172A !important;
    font-family: 'Inter', system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif !important;
    overflow-x: clip !important;
    -webkit-tap-highlight-color: transparent;
}
.block-container { padding: 3.6rem 1rem 4rem 1rem !important; max-width: 1080px; animation: listaiFadeIn 0.22s ease-out; }
@keyframes listaiFadeIn { from { opacity: 0.92; transform: translateY(3px); } to { opacity: 1; transform: translateY(0); } }
[data-testid="stHeader"] { background: rgba(246, 248, 252, 0.85) !important; backdrop-filter: blur(10px); }
[data-stale="true"] { opacity: 0.9 !important; transition: opacity 0.14s ease !important; }
.stElementContainer:has(iframe[height="0"][srcdoc]) { display: none !important; height: 0 !important; margin: 0 !important; padding: 0 !important; }
button, a, input, select, textarea, [role="button"] { touch-action: manipulation; }

h1, h2, h3, h4 { color: #0F172A !important; font-weight: 800 !important; letter-spacing: -0.35px; }
label, .stMarkdown p, .stCheckbox p, .stRadio p { color: #1E293B !important; }
[data-testid="stCaptionContainer"] p, small { color: #64748B !important; font-size: 0.82rem !important; }
section[data-testid="stSidebar"], [data-testid="collapsedControl"], [data-testid="stSidebarCollapsedControl"] { display: none !important; }

/* Inputs e Containers Modernos */
[data-testid="stVerticalBlockBorderWrapper"] {
    background: #FFFFFF !important;
    border: 1px solid #E2E8F0 !important;
    border-radius: 20px !important;
    box-shadow: 0 6px 24px -6px rgba(15, 23, 42, 0.06) !important;
    transition: box-shadow 0.18s ease, border-color 0.18s ease;
}
[data-testid="stTextInput"] input,
[data-testid="stNumberInput"] input,
[data-testid="stTextArea"] textarea,
[data-testid="stDateInput"] input,
[data-testid="stSelectbox"] > div > div {
    border-radius: 12px !important;
    border-color: #E2E8F0 !important;
    background-color: #F8FAFC !important;
}
[data-testid="stTextInput"] input:focus,
[data-testid="stNumberInput"] input:focus,
[data-testid="stTextArea"] textarea:focus {
    background-color: #FFFFFF !important;
    border-color: #0B4EA2 !important;
    box-shadow: 0 0 0 3px rgba(11, 78, 162, 0.12) !important;
}
[data-testid="stAlert"] {
    border-radius: 14px !important;
    border: 1px solid rgba(11, 78, 162, 0.14) !important;
}

/* Campo de preço limpo no celular (sem botões +/- de R$ 0,01 apertando o valor) */
[class*="st-key-preco_limpo"] [data-testid="stNumberInputContainer"] button {
    display: none !important;
}
[class*="st-key-preco_limpo"] [data-testid="stNumberInputContainer"] input {
    padding-right: 0.75rem !important;
}

/* Mercado travado durante compra ativa */
.listai-lock-merc {
    background: linear-gradient(135deg, rgba(217, 30, 42, 0.06) 0%, #FFFFFF 52%, rgba(11, 78, 162, 0.08) 100%);
    border: 1px solid #DBEAFE;
    border-radius: 14px;
    padding: 0.58rem 0.85rem;
    margin-bottom: 0.65rem;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 0.5rem;
    flex-wrap: wrap;
}
.listai-lock-merc-nome { font-size: 0.92rem; font-weight: 800; color: #0F172A; }
.listai-lock-merc-sub { font-size: 0.74rem; color: #64748B; }
.listai-lock-pill {
    background: #EFF6FF;
    color: #0B4EA2;
    border: 1px solid #BFDBFE;
    font-size: 0.70rem;
    font-weight: 800;
    padding: 0.16rem 0.55rem;
    border-radius: 999px;
    white-space: nowrap;
}

/* Topo Moderno com Mescla Fluida de Vermelho e Azul */
.st-key-topo_nubank {
    background:
        radial-gradient(circle at 92% 18%, rgba(59, 130, 246, 0.42) 0%, transparent 45%),
        radial-gradient(circle at 8% 85%, rgba(244, 63, 94, 0.32) 0%, transparent 45%),
        linear-gradient(125deg, #C8102E 0%, #D91E2A 34%, #5E2B7A 68%, #0B4EA2 100%) !important;
    border-radius: 20px !important;
    padding: 0.95rem 1.05rem !important;
    margin-bottom: 0.6rem !important;
    border: 1px solid rgba(255, 255, 255, 0.16) !important;
    box-shadow: 0 10px 26px -6px rgba(11, 78, 162, 0.24), 0 6px 16px -4px rgba(217, 30, 42, 0.20) !important;
    transition: box-shadow 0.2s ease;
}
.st-key-topo_nubank [data-testid="stVerticalBlock"] { background: transparent !important; gap: 0 !important; }
.st-key-topo_nubank [data-testid="stHorizontalBlock"] { display: grid !important; grid-template-columns: minmax(0, 1fr) auto !important; align-items: center !important; gap: 0.65rem !important; width: 100% !important; }
.st-key-topo_nubank [data-testid="stColumn"] { width: 100% !important; min-width: 0 !important; flex: none !important; }
.st-key-topo_nubank [data-testid="stColumn"]:last-child { width: auto !important; justify-self: end !important; }
.listai-nu-user { display: flex; align-items: center; gap: 0.72rem; width: 100%; min-width: 0; }
.listai-nu-texts { flex: 1 1 auto; min-width: 0; }
.listai-nu-brand { font-size: 0.68rem; font-weight: 800; color: rgba(255, 255, 255, 0.86); text-transform: uppercase; letter-spacing: 0.85px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.listai-nu-hello { font-size: 1.22rem; font-weight: 800; color: #FFFFFF; line-height: 1.18; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.listai-nu-sub { font-size: 0.77rem; color: rgba(255, 255, 255, 0.86); margin-top: 2px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.st-key-topo_nubank .stButton > button {
    background: rgba(255, 255, 255, 0.94) !important;
    border: none !important;
    color: #0F172A !important;
    border-radius: 999px !important;
    padding: 0.38rem 0.9rem !important;
    font-size: 0.80rem !important;
    font-weight: 700 !important;
    white-space: nowrap !important;
    width: auto !important;
    box-shadow: 0 4px 12px rgba(15, 23, 42, 0.14) !important;
}
.st-key-topo_nubank .stButton > button p { color: #0F172A !important; font-weight: 700 !important; white-space: nowrap !important; }

/* Banner Superior Estilo Carrossel */
.listai-top-ad-wrap { background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 16px; padding: 0.45rem 0.5rem; margin-bottom: 0.6rem; box-shadow: 0 3px 12px rgba(15, 23, 42, 0.04); }
.listai-top-ad-strip { display: flex; align-items: stretch; gap: 0.45rem; overflow-x: auto; scrollbar-width: none; -webkit-overflow-scrolling: touch; scroll-snap-type: x proximity; }
.listai-top-ad-strip::-webkit-scrollbar { display: none; }
.listai-top-ad-card { position: relative; flex: 0 0 106px; height: 82px; border-radius: 12px; border: 1px solid #E2E8F0; background: linear-gradient(155deg, #FFFFFF 0%, #F8FAFC 100%); overflow: hidden; text-decoration: none !important; display: flex; flex-direction: column; align-items: center; justify-content: center; color: #0F172A !important; scroll-snap-align: start; transition: transform 0.14s ease; }
.listai-top-ad-card:active { transform: scale(0.96); }
.listai-top-ad-card img { width: 100%; height: 100%; object-fit: cover; display: block; }
.listai-top-ad-fallback { padding: 1.45rem 0.42rem 0.35rem 0.42rem; text-align: center; font-size: 0.70rem; font-weight: 700; line-height: 1.18; color: #1E293B; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; word-break: break-word; }
.listai-top-ad-disc { position: absolute; top: 5px; left: 5px; background: linear-gradient(135deg, #D91E2A, #0B4EA2); color: #FFFFFF; font-size: 0.62rem; font-weight: 800; padding: 2px 7px; border-radius: 999px; line-height: 1.2; box-shadow: 0 2px 6px rgba(11, 78, 162, 0.25); }
.listai-top-ad-store { flex: 0 0 88px; height: 82px; border-radius: 12px; border: 1px solid #DBEAFE; background: linear-gradient(145deg, #EFF6FF 0%, #FEF2F2 100%); display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; padding: 0.3rem; text-decoration: none !important; position: relative; scroll-snap-align: start; transition: transform 0.14s ease; }
.listai-top-ad-store:active { transform: scale(0.96); }
.listai-top-ad-info { position: absolute; top: 4px; right: 6px; font-size: 0.65rem; color: #0B4EA2; font-weight: 800; }
.listai-top-ad-store-name { font-size: 0.72rem; font-weight: 800; color: #0F172A; line-height: 1.15; margin-top: 4px; word-break: break-word; }
.listai-top-ad-store-cta { font-size: 0.60rem; color: #0B4EA2; font-weight: 700; margin-top: 2px; }

/* Barra de Navegação Superior (Estilo App Dock) */
.st-key-barra_navegacao {
    background: #FFFFFF !important;
    border: 1px solid #E2E8F0 !important;
    border-radius: 18px !important;
    padding: 0.3rem 0.34rem !important;
    margin-bottom: 0.8rem !important;
    box-shadow: 0 4px 16px rgba(15, 23, 42, 0.05) !important;
}
.st-key-barra_navegacao [data-testid="stVerticalBlock"] { gap: 0 !important; }
.st-key-barra_navegacao [data-testid="stHorizontalBlock"] { display: grid !important; grid-template-columns: repeat(6, minmax(0, 1fr)) !important; gap: 0.22rem !important; width: 100% !important; }
.st-key-barra_navegacao [data-testid="stColumn"] { width: 100% !important; min-width: 0 !important; flex: none !important; }
.st-key-barra_navegacao .stButton > button { border-radius: 13px !important; padding: 0.34rem 0.08rem !important; min-height: 2.65rem !important; line-height: 1.1 !important; box-shadow: none !important; width: 100% !important; transition: background-color 0.16s ease, transform 0.12s ease !important; }
.st-key-barra_navegacao .stButton > button p { font-size: 0.72rem !important; font-weight: 700 !important; line-height: 1.14 !important; margin: 0 !important; white-space: pre-line !important; }
.st-key-barra_navegacao .stButton > button[kind="secondary"] { background: transparent !important; border: none !important; color: #475569 !important; }
.st-key-barra_navegacao .stButton > button[kind="secondary"]:hover { background: #F1F5F9 !important; color: #0F172A !important; }
.st-key-barra_navegacao .stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #D91E2A 0%, #5E2B7A 52%, #0B4EA2 100%) !important;
    color: #FFFFFF !important;
    box-shadow: 0 4px 12px rgba(11, 78, 162, 0.24) !important;
}
.st-key-barra_navegacao .stButton > button[kind="primary"] p { color: #FFFFFF !important; }

/* Leitor Estilo Pix */
.listai-pix-banner { background: linear-gradient(125deg, #C8102E 0%, #5E2B7A 52%, #0B4EA2 100%); color: #FFFFFF; border-radius: 16px; padding: 0.72rem 0.92rem; margin-bottom: 0.55rem; display: flex; align-items: center; justify-content: space-between; gap: 0.6rem; }
.listai-pix-title { font-size: 0.92rem; font-weight: 800; color: #FFFFFF; }
.listai-pix-sub { font-size: 0.75rem; color: rgba(255, 255, 255, 0.88); margin-top: 1px; }
.listai-pix-pill { background: rgba(255, 255, 255, 0.18); backdrop-filter: blur(6px); border: 1px solid rgba(255, 255, 255, 0.34); color: #FFFFFF; font-size: 0.68rem; font-weight: 800; padding: 0.18rem 0.55rem; border-radius: 999px; white-space: nowrap; }
.st-key-leitor_pix_cam { background: #0F172A !important; border: 2px dashed rgba(255, 255, 255, 0.55) !important; border-radius: 16px !important; padding: 0.5rem !important; box-shadow: inset 0 0 0 2px rgba(11, 78, 162, 0.35) !important; }
.st-key-leitor_pix_cam [data-testid="stCameraInput"] video,
.st-key-leitor_pix_cam [data-testid="stCameraInput"] img { border-radius: 12px !important; border: 2px solid #3B82F6 !important; }
.st-key-leitor_pix_cam [data-testid="stCameraInput"] button { background: linear-gradient(135deg, #D91E2A, #0B4EA2) !important; color: #FFFFFF !important; border: none !important; font-weight: 800 !important; border-radius: 999px !important; }
.st-key-leitor_pix_gal [data-testid="stFileUploaderDropzone"] { background: #F8FAFC !important; border: 2px dashed #94A3B8 !important; border-radius: 14px !important; padding: 0.9rem !important; }

/* Versão 2.0: Compra Dividida, Alertas de Oferta & Inflação por Produto */
.listai-split-card { background: linear-gradient(135deg, rgba(217, 30, 42, 0.05) 0%, #FFFFFF 50%, rgba(11, 78, 162, 0.07) 100%); border: 1px solid #DBEAFE; border-radius: 16px; padding: 0.88rem 0.98rem; margin: 0.55rem 0; box-shadow: 0 3px 12px rgba(15, 23, 42, 0.04); }
.listai-split-title { font-size: 0.95rem; font-weight: 800; color: #0B4EA2; margin-bottom: 0.22rem; }
.listai-split-sub { font-size: 0.82rem; color: #334155; line-height: 1.38; }
.listai-alert-card { background: linear-gradient(135deg, #F0FDF4 0%, #FFFFFF 100%); border: 1px solid #BBF7D0; border-radius: 14px; padding: 0.7rem 0.88rem; margin-bottom: 0.45rem; display: flex; justify-content: space-between; align-items: center; gap: 0.6rem; flex-wrap: wrap; }
.listai-alert-title { font-weight: 800; font-size: 0.90rem; color: #0F172A; }
.listai-alert-meta { font-size: 0.77rem; color: #475569; margin-top: 2px; }
.listai-alert-price { text-align: right; font-weight: 800; font-size: 1rem; color: #15803D; }
.listai-trend-up { display: inline-block; background: #FEE2E2; color: #B91C1C; font-size: 0.74rem; font-weight: 800; padding: 0.16rem 0.6rem; border-radius: 999px; }
.listai-trend-down { display: inline-block; background: #DCFCE7; color: #166534; font-size: 0.74rem; font-weight: 800; padding: 0.16rem 0.6rem; border-radius: 999px; }

/* Grids Fixos */
[class*="st-key-kpi_2cols"] [data-testid="stHorizontalBlock"], .st-key-row_qtd_preco [data-testid="stHorizontalBlock"],
.st-key-add_lista_row [data-testid="stHorizontalBlock"],
.st-key-lista_chk_box [data-testid="stHorizontalBlock"], [class*="st-key-compra_grp_"] [data-testid="stHorizontalBlock"],
[class*="st-key-edit_qp_"] [data-testid="stHorizontalBlock"], [class*="st-key-edit_btns_"] [data-testid="stHorizontalBlock"],
[class*="st-key-kpi_3cols"] [data-testid="stHorizontalBlock"],
.st-key-foto_btns_row [data-testid="stHorizontalBlock"], .st-key-foto_pos_row [data-testid="stHorizontalBlock"],
[class*="st-key-mkt_card_"] [data-testid="stHorizontalBlock"], .st-key-fam_bar [data-testid="stHorizontalBlock"],
[class*="st-key-adm_ad_row_"] [data-testid="stHorizontalBlock"] {
    display: grid !important; gap: 0.45rem !important; align-items: center !important; width: 100% !important;
}
[class*="st-key-kpi_2cols"] [data-testid="stHorizontalBlock"], [class*="st-key-edit_qp_"] [data-testid="stHorizontalBlock"],
.st-key-foto_btns_row [data-testid="stHorizontalBlock"], .st-key-foto_pos_row [data-testid="stHorizontalBlock"] { grid-template-columns: repeat(2, minmax(0, 1fr)) !important; }
.st-key-row_qtd_preco [data-testid="stHorizontalBlock"] { grid-template-columns: 0.9fr 1.1fr !important; align-items: end !important; }
.st-key-add_lista_row [data-testid="stHorizontalBlock"] { grid-template-columns: minmax(0, 1fr) 64px !important; align-items: end !important; }
.st-key-lista_chk_box [data-testid="stHorizontalBlock"] { grid-template-columns: minmax(0, 1fr) 40px 40px !important; gap: 0.25rem !important; }
.st-key-fam_bar [data-testid="stHorizontalBlock"] { grid-template-columns: minmax(0, 1fr) auto !important; gap: 0.45rem !important; }
[class*="st-key-compra_grp_"] [data-testid="stHorizontalBlock"], [class*="st-key-adm_ad_row_"] [data-testid="stHorizontalBlock"] { grid-template-columns: minmax(0, 1fr) 42px !important; gap: 0.35rem !important; }
[class*="st-key-edit_btns_"] [data-testid="stHorizontalBlock"] { grid-template-columns: repeat(3, minmax(0, 1fr)) !important; gap: 0.32rem !important; }
[class*="st-key-edit_btns_"] .stButton > button, [class*="st-key-edit_btns_"] .stFormSubmitButton > button {
    font-size: 0.78rem !important; padding: 0.36rem 0.2rem !important; white-space: nowrap !important;
}
[class*="st-key-kpi_4cols"] [data-testid="stHorizontalBlock"] { display: grid !important; grid-template-columns: repeat(4, minmax(0, 1fr)) !important; gap: 0.5rem !important; width: 100% !important; }
[class*="st-key-kpi_3cols"] [data-testid="stHorizontalBlock"] { display: grid !important; grid-template-columns: repeat(3, minmax(0, 1fr)) !important; gap: 0.4rem !important; width: 100% !important; }
[class*="st-key-kpi_3cols"] .stButton > button { font-size: 0.76rem !important; padding: 0.42rem 0.2rem !important; white-space: nowrap !important; }
[class*="st-key-mkt_card_"] [data-testid="stHorizontalBlock"] { grid-template-columns: minmax(0, 1fr) auto !important; align-items: center !important; }
[class*="st-key-kpi_2cols"] [data-testid="stColumn"], [class*="st-key-kpi_3cols"] [data-testid="stColumn"],
[class*="st-key-kpi_4cols"] [data-testid="stColumn"], .st-key-row_qtd_preco [data-testid="stColumn"],
.st-key-add_lista_row [data-testid="stColumn"], .st-key-lista_chk_box [data-testid="stColumn"],
[class*="st-key-compra_grp_"] [data-testid="stColumn"], [class*="st-key-edit_qp_"] [data-testid="stColumn"],
[class*="st-key-edit_btns_"] [data-testid="stColumn"], .st-key-foto_btns_row [data-testid="stColumn"],
.st-key-foto_pos_row [data-testid="stColumn"], [class*="st-key-mkt_card_"] [data-testid="stColumn"],
.st-key-fam_bar [data-testid="stColumn"], [class*="st-key-adm_ad_row_"] [data-testid="stColumn"] { width: 100% !important; min-width: 0 !important; flex: none !important; }

/* Gravador de Áudio Fallback (sem cortar texto de erro) */
.st-key-acao_voz_fallback [data-testid="stAudioInput"] { width: 100% !important; margin: 0 !important; }
.st-key-acao_voz_fallback [data-testid="stAudioInput"] > div { background: linear-gradient(135deg, #FEF2F2, #EFF6FF) !important; border: 1.5px solid #CBD5E1 !important; border-radius: 14px !important; height: auto !important; min-height: 44px !important; padding: 0.25rem 0.5rem !important; }

/* Compra Ativa, Lista & Família */
.st-key-lista_chk_box .stButton > button, [class*="st-key-compra_grp_"] .stButton > button { padding: 0.25rem 0.2rem !important; min-height: 2.1rem !important; font-size: 0.85rem !important; }
.st-key-lista_chk_box .stCheckbox { margin: 0 !important; }
.st-key-lista_chk_box .stCheckbox label p { font-size: 0.88rem !important; line-height: 1.25 !important; word-break: break-word !important; }
.listai-fam-badge { background: linear-gradient(135deg, #FEF2F2, #EFF6FF); border: 1px solid #E2E8F0; border-radius: 12px; padding: 0.48rem 0.78rem; font-size: 0.82rem; font-weight: 700; color: #0F172A; }
.listai-fam-code { background: #FFFFFF; border: 1px dashed #0B4EA2; color: #0B4EA2; padding: 0.08rem 0.45rem; border-radius: 6px; font-family: monospace; font-size: 0.86rem; font-weight: 800; }
.listai-start-hero { background: linear-gradient(135deg, rgba(217, 30, 42, 0.06) 0%, #FFFFFF 50%, rgba(11, 78, 162, 0.07) 100%); border: 1px solid #E2E8F0; border-radius: 16px; padding: 1.05rem 1.1rem; margin-bottom: 0.75rem; }
.listai-start-hero h3 { margin: 0 0 0.25rem 0 !important; font-size: 1.08rem !important; color: #0F172A !important; }
.listai-start-hero p { margin: 0 !important; font-size: 0.85rem !important; color: #475569 !important; }
.listai-compra-banner { background: linear-gradient(135deg, rgba(217, 30, 42, 0.06) 0%, #FFFFFF 52%, rgba(11, 78, 162, 0.08) 100%); border: 1px solid #E2E8F0; border-radius: 16px; padding: 0.85rem 1rem; margin-bottom: 0.65rem; display: flex; justify-content: space-between; align-items: center; gap: 0.6rem; flex-wrap: wrap; }
.listai-compra-eyebrow { font-size: 0.70rem; font-weight: 800; color: #D91E2A; text-transform: uppercase; letter-spacing: 0.6px; }
.listai-compra-merc { font-size: 1.08rem; font-weight: 800; color: #0F172A; margin-top: 2px; }
.listai-compra-data { font-size: 0.80rem; color: #64748B; margin-top: 2px; }
.listai-compra-total-box { text-align: right; }
.listai-compra-total-lbl { font-size: 0.72rem; color: #64748B; font-weight: 600; }
.listai-compra-total-val { font-size: 1.32rem; font-weight: 800; color: #0B4EA2; line-height: 1.1; }
.listai-rec-row { background: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 12px; padding: 0.48rem 0.7rem; min-width: 0; transition: background-color 0.15s ease; }
.listai-rec-nome { font-weight: 700; font-size: 0.88rem; color: #0F172A; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.listai-rec-meta { font-size: 0.76rem; color: #64748B; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

/* Banco de Dados de Preços & Tabelas Estilizadas */
.listai-db-head { background: linear-gradient(135deg, #FFFFFF 0%, #F8FAFC 100%); border: 1px solid #E2E8F0; border-radius: 16px; padding: 0.8rem 0.95rem; margin: 0.45rem 0 0.35rem 0; display: flex; justify-content: space-between; align-items: center; gap: 0.6rem; flex-wrap: wrap; box-shadow: 0 2px 10px rgba(15, 23, 42, 0.03); }
.listai-db-title { font-size: 0.98rem; font-weight: 800; color: #0F172A; }
.listai-db-sub { font-size: 0.77rem; color: #64748B; margin-top: 2px; }
.listai-db-badges { display: flex; flex-wrap: wrap; gap: 0.3rem; align-items: center; }
.listai-db-wrap { background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 16px; overflow: hidden; margin: 0.25rem 0 0.6rem 0; box-shadow: 0 3px 12px rgba(15, 23, 42, 0.04); }
.listai-db-table { width: 100%; border-collapse: collapse; font-size: 0.86rem; table-layout: auto; }
.listai-db-table thead th { background: linear-gradient(90deg, rgba(217, 30, 42, 0.06), rgba(11, 78, 162, 0.07)); color: #334155; font-weight: 800; font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.5px; padding: 0.62rem 0.8rem; border-bottom: 1px solid #E2E8F0; text-align: left; white-space: nowrap; }
.listai-db-table thead th.num { text-align: right; }
.listai-db-table tbody tr { border-bottom: 1px solid #F1F5F9; transition: background 0.15s ease; }
.listai-db-table tbody tr:nth-child(even) { background: #FAFBFD; }
.listai-db-table tbody tr:hover { background: #EFF6FF; }
.listai-db-table tbody tr:last-child { border-bottom: none; }
.listai-db-table tbody td { padding: 0.58rem 0.8rem; vertical-align: middle; color: #1E293B; }
.listai-db-prod { font-weight: 700; color: #0F172A; font-size: 0.89rem; word-break: break-word; line-height: 1.25; }
.listai-db-meta { font-size: 0.74rem; color: #64748B; margin-top: 2px; line-height: 1.25; }
.listai-db-price { text-align: right; font-weight: 800; color: #0B4EA2; font-size: 0.92rem; white-space: nowrap; font-variant-numeric: tabular-nums; }
.listai-db-price-best { color: #15803D; }
.listai-db-status { text-align: right; white-space: nowrap; }
.listai-st-best { display: inline-block; background: #DCFCE7; color: #166534; border: 1px solid #BBF7D0; font-size: 0.71rem; font-weight: 800; padding: 0.14rem 0.52rem; border-radius: 999px; }
.listai-st-up { display: inline-block; background: #FEF2F2; color: #B91C1C; border: 1px solid #FECACA; font-size: 0.71rem; font-weight: 700; padding: 0.14rem 0.52rem; border-radius: 999px; }
.listai-st-only { display: inline-block; background: #F1F5F9; color: #475569; border: 1px solid #E2E8F0; font-size: 0.71rem; font-weight: 600; padding: 0.14rem 0.52rem; border-radius: 999px; }

.listai-pill-best { background: #DCFCE7; color: #166534; border: 1px solid #BBF7D0; font-size: 0.72rem; font-weight: 800; padding: 0.16rem 0.55rem; border-radius: 999px; }
.listai-pill-mid { background: #EFF6FF; color: #0B4EA2; border: 1px solid #DBEAFE; font-size: 0.72rem; font-weight: 800; padding: 0.16rem 0.55rem; border-radius: 999px; }
.listai-pill-high { background: #FEE2E2; color: #B91C1C; border: 1px solid #FECACA; font-size: 0.72rem; font-weight: 800; padding: 0.16rem 0.55rem; border-radius: 999px; }
.listai-pill-muted { background: #F1F5F9; color: #475569; border: 1px solid #E2E8F0; font-size: 0.72rem; font-weight: 700; padding: 0.16rem 0.55rem; border-radius: 999px; }

.listai-mkt-item { display: flex; align-items: flex-start; gap: 0.65rem; min-width: 0; }
.listai-mkt-rank { width: 38px; height: 38px; border-radius: 12px; background: linear-gradient(135deg, #FEF2F2, #EFF6FF); border: 1px solid #E2E8F0; color: #0F172A; font-weight: 800; font-size: 0.9rem; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.listai-mkt-rank-top { background: linear-gradient(135deg, #D91E2A, #0B4EA2); color: #FFFFFF; border: none; box-shadow: 0 4px 10px rgba(11, 78, 162, 0.22); }
.listai-mkt-info { min-width: 0; flex: 1; }
.listai-mkt-name { font-size: 0.96rem; font-weight: 800; color: #0F172A; word-break: break-word; }
.listai-mkt-meta { font-size: 0.77rem; color: #64748B; margin-top: 2px; word-break: break-word; }
.listai-mkt-tags { display: flex; flex-wrap: wrap; gap: 0.28rem; margin-top: 0.34rem; }

/* Avatares, Foto Clicável e Prévia */
.listai-avatar, .listai-avatar-solid { border-radius: 50%; color: #FFFFFF; font-weight: 800; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.listai-avatar { background: rgba(255, 255, 255, 0.2); backdrop-filter: blur(6px); border: 2px solid rgba(255, 255, 255, 0.85); }
.listai-avatar-solid { background: linear-gradient(135deg, #D91E2A, #0B4EA2); border: 2px solid #FFFFFF; box-shadow: 0 4px 12px rgba(11, 78, 162, 0.2); }
.listai-avatar-img { border-radius: 50%; object-fit: cover; border: 2px solid rgba(255, 255, 255, 0.92); flex-shrink: 0; display: block; }
.listai-foto-preview { display: flex; flex-direction: column; align-items: center; margin: 0.35rem 0 0.6rem 0; }
.listai-foto-preview img { width: 132px; height: 132px; border-radius: 50%; object-fit: cover; border: 3px solid #0B4EA2; box-shadow: 0 6px 18px rgba(11, 78, 162, 0.22); }
.st-key-perfil_hero_top [data-testid="stHorizontalBlock"] { display: grid !important; grid-template-columns: 78px minmax(0, 1fr) !important; align-items: center !important; gap: 0.85rem !important; width: 100% !important; }
.st-key-perfil_hero_top [data-testid="stColumn"] { width: 100% !important; min-width: 0 !important; flex: none !important; }
.st-key-avatar_clicavel, .st-key-avatar_clicavel [data-testid="stVerticalBlock"], .listai-avatar-wrap { position: relative !important; width: 78px !important; height: 78px !important; border-radius: 50% !important; gap: 0 !important; }
.st-key-avatar_clicavel { cursor: pointer !important; }
.listai-cam-badge { position: absolute; right: 0; bottom: 0; width: 26px; height: 26px; border-radius: 50%; background: linear-gradient(135deg, #D91E2A, #0B4EA2); border: 2px solid #FFFFFF; color: #FFFFFF; font-size: 12px; display: flex; align-items: center; justify-content: center; pointer-events: none; }
.st-key-avatar_clicavel [data-testid="stFileUploader"] { position: absolute !important; inset: 0 !important; width: 78px !important; height: 78px !important; opacity: 0.001 !important; z-index: 20 !important; margin: 0 !important; padding: 0 !important; overflow: hidden !important; border-radius: 50% !important; }
.st-key-avatar_clicavel [data-testid="stFileUploaderDropzone"], .st-key-avatar_clicavel [data-testid="stFileUploaderDropzone"] button { position: absolute !important; inset: 0 !important; width: 100% !important; height: 100% !important; min-height: 78px !important; padding: 0 !important; border: none !important; border-radius: 50% !important; }
.st-key-avatar_clicavel [data-testid="stFileUploaderDropzoneInstructions"] { display: none !important; }
.st-key-foto_btns_row .stButton > button { padding: 0.28rem 0.5rem !important; min-height: 2.1rem !important; font-size: 0.80rem !important; margin-top: 0.35rem !important; }

/* Header do Login (Mescla Fluida Vermelho + Azul, Sem Visual Institucional) */
.listai-header {
    background:
        radial-gradient(circle at 90% 15%, rgba(59, 130, 246, 0.45) 0%, transparent 45%),
        radial-gradient(circle at 10% 90%, rgba(244, 63, 94, 0.35) 0%, transparent 45%),
        linear-gradient(125deg, #C8102E 0%, #D91E2A 34%, #5E2B7A 68%, #0B4EA2 100%);
    padding: 1.15rem 1.25rem;
    border-radius: 22px;
    border: 1px solid rgba(255, 255, 255, 0.18);
    color: #FFFFFF !important;
    margin-bottom: 0.85rem;
    box-shadow: 0 12px 28px -6px rgba(11, 78, 162, 0.26), 0 6px 16px -4px rgba(217, 30, 42, 0.20);
}
.listai-header-top { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 0.55rem; }
.listai-brand { display: flex; align-items: center; gap: 0.72rem; }
.listai-logo-badge { background: rgba(255, 255, 255, 0.96); width: 44px; height: 44px; border-radius: 14px; display: flex; align-items: center; justify-content: center; flex-shrink: 0; box-shadow: 0 4px 12px rgba(15, 23, 42, 0.16); }
.listai-header h1 { margin: 0 !important; font-size: 1.55rem !important; color: #FFFFFF !important; letter-spacing: -0.4px; }
.listai-header p { margin: 0.35rem 0 0 0 !important; font-size: 0.88rem !important; color: rgba(255, 255, 255, 0.9) !important; }
.listai-pill { background: rgba(255, 255, 255, 0.18); backdrop-filter: blur(8px); border: 1px solid rgba(255, 255, 255, 0.32); color: #FFFFFF !important; padding: 0.24rem 0.72rem; border-radius: 999px; font-size: 0.70rem; font-weight: 800; letter-spacing: 0.4px; }

.listai-winner-card { background: linear-gradient(135deg, rgba(217, 30, 42, 0.05) 0%, #FFFFFF 52%, rgba(11, 78, 162, 0.07) 100%); border: 1px solid #DBEAFE; border-radius: 16px; padding: 0.95rem 1.05rem; color: #0F172A; margin-bottom: 0.8rem; display: flex; justify-content: space-between; align-items: center; gap: 0.75rem; flex-wrap: wrap; box-shadow: 0 4px 14px rgba(15, 23, 42, 0.04); }
.listai-winner-card h3 { margin: 0 0 0.2rem 0 !important; font-size: 1.05rem !important; color: #0B4EA2 !important; }
.listai-winner-price { font-size: 1.35rem; font-weight: 800; color: #15803D; }
.listai-eco-pill { display: inline-block; background: linear-gradient(135deg, #D91E2A, #0B4EA2); color: #FFFFFF; font-size: 0.72rem; font-weight: 700; padding: 0.18rem 0.6rem; border-radius: 999px; margin-top: 4px; }
.listai-profile-info h3 { margin: 0 !important; font-size: 1.15rem !important; }
.listai-profile-info span { color: #64748B; font-size: 0.84rem; display: block; margin-top: 2px; }
.listai-foto-dica { color: #0B4EA2 !important; font-weight: 600; font-size: 0.78rem !important; }
.listai-ad-badge { display: inline-block; background: linear-gradient(135deg, rgba(217, 30, 42, 0.12), rgba(11, 78, 162, 0.12)); color: #0F172A; font-size: 0.68rem; font-weight: 800; padding: 0.14rem 0.52rem; border-radius: 999px; margin-right: 0.3rem; }
.listai-ad-cupom { display: inline-block; background: #EFF6FF; color: #0B4EA2; border: 1px dashed #0B4EA2; font-size: 0.70rem; font-weight: 800; padding: 0.08rem 0.45rem; border-radius: 6px; margin-left: 0.35rem; font-family: monospace; }

/* Histórico e Feed */
.listai-hist-card { background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 16px; padding: 0.8rem 0.95rem 0.65rem 0.95rem; margin-bottom: 0.4rem; box-shadow: 0 2px 10px rgba(15, 23, 42, 0.03); }
.listai-hist-head { display: flex; justify-content: space-between; align-items: center; gap: 0.5rem; flex-wrap: wrap; }
.listai-hist-title { font-size: 0.96rem; font-weight: 800; color: #0F172A; display: flex; align-items: center; gap: 0.4rem; flex-wrap: wrap; }
.listai-hist-badge { background: linear-gradient(135deg, #FEF2F2, #EFF6FF); color: #0B4EA2; border: 1px solid #DBEAFE; font-size: 0.71rem; font-weight: 700; padding: 0.1rem 0.52rem; border-radius: 999px; }
.listai-hist-total { font-size: 1rem; font-weight: 800; color: #0B4EA2; }
.listai-hist-track { width: 100%; height: 6px; background: #F1F5F9; border-radius: 999px; overflow: hidden; margin-top: 0.5rem; }
.listai-hist-fill { height: 100%; background: linear-gradient(90deg, #D91E2A 0%, #5E2B7A 50%, #0B4EA2 100%); border-radius: 999px; transition: width 0.35s ease; }
.listai-hist-item { display: flex; justify-content: space-between; align-items: center; gap: 0.6rem; padding: 0.48rem 0.15rem; border-bottom: 1px solid #F1F5F9; }
.listai-hist-item:last-child, .listai-feed-row:last-child { border-bottom: none; }
.listai-hist-prod, .listai-feed-name { font-weight: 700; color: #0F172A; font-size: 0.90rem; word-break: break-word; }
.listai-hist-meta { font-size: 0.77rem; color: #64748B; margin-top: 2px; }
.listai-hist-right { text-align: right; flex-shrink: 0; }
.listai-hist-val { font-weight: 800; color: #D91E2A; font-size: 0.90rem; }
.listai-hist-unit { font-size: 0.74rem; color: #64748B; }
.listai-feed-day { display: flex; justify-content: space-between; align-items: center; margin: 0.75rem 0 0.32rem 0; padding: 0 0.25rem; font-size: 0.81rem; font-weight: 800; color: #334155; }
.listai-feed-day span:last-child { color: #0B4EA2; }
.listai-feed-box { background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 16px; padding: 0.2rem 0.85rem; margin-bottom: 0.55rem; box-shadow: 0 2px 10px rgba(15, 23, 42, 0.03); }
.listai-feed-row { display: flex; align-items: center; justify-content: space-between; gap: 0.6rem; padding: 0.6rem 0; border-bottom: 1px solid #F1F5F9; }
.listai-feed-left { display: flex; align-items: center; gap: 0.62rem; min-width: 0; flex: 1; }
.listai-feed-info { min-width: 0; }
.listai-feed-ico { width: 36px; height: 36px; border-radius: 11px; background: linear-gradient(135deg, #FEF2F2, #EFF6FF); border: 1px solid #E2E8F0; display: flex; align-items: center; justify-content: center; font-size: 0.95rem; font-weight: 800; color: #0F172A; flex-shrink: 0; }
.listai-feed-tags { display: flex; flex-wrap: wrap; gap: 0.3rem; margin-top: 3px; }
.listai-feed-tag { background: #F1F5F9; color: #475569; font-size: 0.70rem; font-weight: 600; padding: 0.08rem 0.45rem; border-radius: 999px; }
.listai-feed-tag-cat { background: #EFF6FF; color: #0B4EA2; }

/* Botões, DataFrames e Métricas */
[data-testid="stDataFrame"] { border: 1px solid #E2E8F0 !important; border-radius: 16px !important; overflow: hidden !important; background: #FFFFFF !important; }
div[data-testid="stMetric"] {
    background: linear-gradient(145deg, #FFFFFF 0%, #F8FAFC 100%) !important;
    border: 1px solid #E2E8F0 !important;
    padding: 12px 15px;
    border-radius: 16px;
    box-shadow: 0 3px 12px rgba(15, 23, 42, 0.04);
}
div[data-testid="stMetricLabel"] p { color: #64748B !important; font-weight: 600 !important; font-size: 0.80rem !important; }
div[data-testid="stMetricValue"] { color: #0F172A !important; font-weight: 800 !important; font-size: 1.35rem !important; }
.stButton > button, .stLinkButton > a, .stFormSubmitButton > button { border-radius: 13px !important; font-weight: 700 !important; font-size: 0.90rem !important; transition: transform 0.12s ease, opacity 0.15s ease, box-shadow 0.15s ease !important; }
.stButton > button:active, .stLinkButton > a:active, .stFormSubmitButton > button:active { transform: scale(0.98) !important; }
.stButton > button[kind="primary"], .stFormSubmitButton button[kind*="primary"], button[data-testid="stBaseButton-primary"], button[data-testid="stBaseButton-primaryFormSubmit"] {
    background: linear-gradient(125deg, #D91E2A 0%, #5E2B7A 52%, #0B4EA2 100%) !important;
    border: none !important;
    color: #FFFFFF !important;
    box-shadow: 0 6px 16px rgba(11, 78, 162, 0.20), 0 3px 8px rgba(217, 30, 42, 0.16) !important;
}
.stButton > button[kind="primary"] p, .stFormSubmitButton button[kind*="primary"] p, button[data-testid="stBaseButton-primary"] p, button[data-testid="stBaseButton-primaryFormSubmit"] p { color: #FFFFFF !important; }
.stButton > button[kind="secondary"] { background-color: #FFFFFF !important; border: 1px solid #CBD5E1 !important; color: #1E293B !important; }
.stButton > button[kind="secondary"]:hover { border-color: #0B4EA2 !important; background-color: #F8FAFC !important; }
div[data-testid="stProgress"] > div > div > div > div { background: linear-gradient(90deg, #D91E2A 0%, #5E2B7A 50%, #0B4EA2 100%) !important; transition: width 0.3s ease !important; }

/* Todos os Botões Expansíveis do App (Mescla Vermelho + Azul) */
[data-testid="stExpander"] details {
    background: #FFFFFF !important;
    border: 1.5px solid rgba(11, 78, 162, 0.18) !important;
    border-radius: 16px !important;
    overflow: hidden !important;
    box-shadow: 0 4px 14px rgba(15, 23, 42, 0.04) !important;
    transition: border-color 0.18s ease, box-shadow 0.18s ease, transform 0.14s ease !important;
}
[data-testid="stExpander"] details:hover {
    border-color: rgba(217, 30, 42, 0.35) !important;
    box-shadow: 0 6px 18px rgba(11, 78, 162, 0.10) !important;
    transform: translateY(-1px);
}
[data-testid="stExpander"] summary {
    display: flex !important;
    align-items: center !important;
    gap: 0.62rem !important;
    padding: 0.76rem 0.95rem !important;
    background: linear-gradient(135deg, rgba(217, 30, 42, 0.06) 0%, #FFFFFF 48%, rgba(11, 78, 162, 0.08) 100%) !important;
    cursor: pointer !important;
    transition: background 0.18s ease !important;
}
[data-testid="stExpander"] details:not([open]) > summary:hover {
    background: linear-gradient(135deg, rgba(217, 30, 42, 0.10) 0%, #FFFFFF 48%, rgba(11, 78, 162, 0.13) 100%) !important;
}
[data-testid="stExpander"] summary p {
    font-weight: 800 !important;
    color: #0F172A !important;
    font-size: 0.90rem !important;
    line-height: 1.25 !important;
    margin: 0 !important;
}
[data-testid="stExpander"] summary [data-testid="stExpanderToggleIcon"] {
    color: #0B4EA2 !important;
    background: linear-gradient(135deg, rgba(217, 30, 42, 0.12), rgba(11, 78, 162, 0.15)) !important;
    border-radius: 9px !important;
    width: 26px !important;
    height: 26px !important;
    padding: 4px !important;
    box-sizing: border-box !important;
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
    flex-shrink: 0 !important;
    transition: background 0.18s ease, color 0.18s ease !important;
}

/* Quando o usuário abre o botão: cabeçalho acende no degradê Vermelho + Azul */
[data-testid="stExpander"] details[open] > summary {
    background: linear-gradient(125deg, #D91E2A 0%, #5E2B7A 52%, #0B4EA2 100%) !important;
}
[data-testid="stExpander"] details[open] > summary p,
[data-testid="stExpander"] details[open] > summary span,
[data-testid="stExpander"] details[open] > summary svg {
    color: #FFFFFF !important;
}
[data-testid="stExpander"] details[open] > summary [data-testid="stExpanderToggleIcon"] {
    background: rgba(255, 255, 255, 0.22) !important;
    color: #FFFFFF !important;
}

/* Conteúdo interno quando aberto */
[data-testid="stExpanderDetails"] {
    background: #FFFFFF !important;
    border-top: 1px solid #E2E8F0 !important;
    padding: 0.85rem 0.95rem 0.95rem 0.95rem !important;
}

@media (max-width: 680px) {
    .block-container { padding: 3.9rem 0.65rem 5.8rem 0.65rem !important; }
    .st-key-topo_nubank { padding: 0.85rem 0.9rem !important; margin-bottom: 0.5rem !important; border-radius: 18px !important; }
    .listai-nu-hello { font-size: 1.06rem !important; }
    .st-key-topo_nubank .stButton > button { padding: 0.32rem 0.72rem !important; font-size: 0.76rem !important; }
    div[data-testid="stMetric"] { padding: 9px 12px !important; }
    div[data-testid="stMetricValue"] { font-size: 1.15rem !important; }
    [class*="st-key-kpi_4cols"] [data-testid="stHorizontalBlock"] { grid-template-columns: repeat(2, minmax(0, 1fr)) !important; }
    [class*="st-key-mkt_card_"] [data-testid="stHorizontalBlock"] { grid-template-columns: 1fr !important; }
    .st-key-barra_navegacao { padding: 0.24rem 0.24rem !important; margin-bottom: 0.6rem !important; border-radius: 16px !important; }
    .st-key-barra_navegacao [data-testid="stHorizontalBlock"] { gap: 0.12rem !important; }
    .st-key-barra_navegacao .stButton > button { min-height: 2.4rem !important; padding: 0.2rem 0.02rem !important; }
    .st-key-barra_navegacao .stButton > button p { font-size: 0.59rem !important; }
    .listai-db-table thead th, .listai-db-table tbody td { padding: 0.48rem 0.54rem; }
    .listai-db-prod { font-size: 0.84rem; }
    .listai-db-price { font-size: 0.86rem; }
}
</style>"""

LOGO_SVG = '<div class="listai-logo-badge"><svg width="24" height="24" viewBox="0 0 24 24" fill="none"><defs><linearGradient id="lg" x1="0" y1="12" x2="24" y2="4" gradientUnits="userSpaceOnUse"><stop offset="0%" stop-color="#D91E2A"/><stop offset="55%" stop-color="#5E2B7A"/><stop offset="100%" stop-color="#0B4EA2"/></linearGradient></defs><path d="M2 4H5L7.4 14.5C7.6 15.4 8.4 16 9.3 16H17.5C18.4 16 19.2 15.4 19.4 14.5L21 7H6" stroke="url(#lg)" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/><path d="M9.5 10.2L12 12.6L19.5 4.8" stroke="url(#lg)" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"/><circle cx="9.5" cy="19.5" r="1.6" fill="#D91E2A"/><circle cx="17" cy="19.5" r="1.6" fill="#0B4EA2"/></svg></div>'

TERMOS_USO_PADRAO = """**Termos de Uso e Política de Privacidade — Listaí**

1. **Finalidade do Aplicativo:** O Listaí é uma ferramenta colaborativa para organizar listas de compras, acompanhar gastos pessoais e comparar preços informados por usuários em supermercados da sua região.
2. **Preços Colaborativos:** Os valores exibidos no banco de preços e no ranking de mercados são informados pela comunidade e podem sofrer alterações nas lojas sem aviso prévio.
3. **Versão Beta e Planos Futuros:** O uso atual está liberado gratuitamente durante o período Beta. Novos recursos ou planos mensais poderão ser implementados após os primeiros meses, sempre com aviso prévio aos usuários.
4. **Privacidade e Dados (LGPD):** Seus dados de cadastro (usuário, nome, e-mail/WhatsApp opcionais), compras, listas, favoritos, foto de perfil e localização aproximada (GPS quando autorizado) são usados exclusivamente para o funcionamento do app e não são vendidos a terceiros.
5. **Exclusão de Conta e Retenção de Dados:** Você pode excluir sua conta e todos os seus dados pessoais a qualquer momento no aplicativo em **👤 Perfil → 🗑️ Excluir minha conta e dados**, ou pela página pública da web (**?excluir_conta=1**). A exclusão é **imediata e permanente** para dados de cadastro, perfil, foto, histórico de compras, lista pessoal, favoritos, orçamento e GPS. Preços públicos já compartilhados no Banco de Preços da Comunidade permanecem apenas de forma agregada/anônima sem vínculo com sua conta."""

def carregar_texto_termos():
    pasta = "TERMOS"
    if os.path.isdir(pasta):
        textos = []
        for nome in sorted(os.listdir(pasta)):
            if nome.lower().endswith((".txt", ".md")):
                try:
                    with open(os.path.join(pasta, nome), "r", encoding="utf-8") as f:
                        if conteudo := f.read().strip():
                            textos.append(conteudo)
                except Exception:
                    pass
        if textos:
            return "\n\n---\n\n".join(textos)
    return TERMOS_USO_PADRAO


# --- Constantes ---
PASTA_DADOS_USUARIOS = "dados_usuarios"
ARQUIVO_COMUNIDADE = "precos_comunidade.csv"
ARQUIVO_MERCADOS = "supermercados.json"
ARQUIVO_USUARIOS = "usuarios.json"
ARQUIVO_ANUNCIOS = "anuncios.json"

NAV_ITENS = [("🛒", "Compra"), ("📝", "Lista"), ("📊", "Gráficos"), ("🧾", "Histórico"), ("🏆", "Preços"), ("🗺️", "Mercados")]
PAGINAS = [f"{ico} {txt}" for ico, txt in NAV_ITENS]
PAGINA_PERFIL = "👤 Perfil"
PERGUNTAS_SEGURANCA = [
    "Qual o nome do seu primeiro pet?",
    "Qual sua cidade natal?",
    "Qual o nome da sua mãe?",
    "Qual sua comida favorita?",
    "Qual o nome da sua escola de infância?",
]

COLUNAS = ["Data", "Região", "Supermercado", "Produto", "Categoria", "Quantidade", "Preço Unitário", "Total"]
COLUNAS_PRE_LISTA = ["ID", "Produto", "Quantidade", "Categoria", "Comprado"]
COLUNAS_COMUNIDADE = ["Data", "Região", "Supermercado", "Produto", "Categoria", "Preço Unitário", "Usuário"]

OVERPASS_SERVERS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://z.overpass-api.de/api/interpreter",
]
TRADUCAO_LOJA = {
    "supermarket": "Supermercado",
    "wholesale": "Atacarejo",
    "convenience": "Mercearia / Minimercado",
    "greengrocer": "Hortifruti / Sacolão",
}
RAIO_OPCOES = [1, 3, 5, 10, 15]
RAIO_LABELS = {1: "1 km · A pé", 3: "3 km · Bairro", 5: "5 km · Região", 10: "10 km · Cidade", 15: "15 km · Amplo"}
EXTENSOES_FOTO = ("jpg", "png", "webp")
MAX_FOTO_BYTES = 25 * 1024 * 1024
CHAVES_EDITOR_FOTO = ("foto_rascunho", "editando_foto", "foto_ed_modo", "foto_ed_zoom", "foto_ed_px", "foto_ed_py", "foto_ed_rot")
ALFABETO_CASA = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"

ANUNCIOS_PADRAO = [
    {"id": None, "titulo": "🔥 Ofertas Amazon", "descricao": "Descontos em café, bebidas, limpeza e despensa.", "texto_botao": "Amazon", "url": "https://www.amazon.com.br/", "categoria": "Geral", "regiao": "", "cupom": "", "desconto": "-15%", "imagem_url": "", "script_html": ""},
    {"id": None, "titulo": "🧽 Limpeza e Casa", "descricao": "Sabão, amaciante e multiuso em promoção no Mercado Livre.", "texto_botao": "Mercado Livre", "url": "https://www.mercadolivre.com.br/", "categoria": "Limpeza", "regiao": "", "cupom": "", "desconto": "-10%", "imagem_url": "", "script_html": ""},
    {"id": None, "titulo": "🐾 Mundo Pet", "descricao": "Ração, petiscos e tapetes higiênicos na Shopee.", "texto_botao": "Shopee", "url": "https://shopee.com.br/", "categoria": "Pet Shop", "regiao": "", "cupom": "", "desconto": "-20%", "imagem_url": "", "script_html": ""},
    {"id": None, "titulo": "☕ Café e Despensa", "descricao": "Compare kits econômicos com entrega rápida na Amazon.", "texto_botao": "Amazon", "url": "https://www.amazon.com.br/", "categoria": "Bebidas", "regiao": "", "cupom": "", "desconto": "-12%", "imagem_url": "", "script_html": ""},
]

ICONES_CATEGORIA = {
    "Alimentos": "🍚", "Bebidas": "🥤", "Hortifruti": "🥬", "Açougue e Peixaria": "🥩",
    "Frios e Laticínios": "🧀", "Padaria": "🥖", "Limpeza": "🧽", "Higiene Pessoal": "🧴",
    "Pet Shop": "🐾", "Utilidades Domésticas": "🏠", "Outros": "📦",
}
LISTA_CATEGORIAS = list(ICONES_CATEGORIA.keys())

CATEGORIAS_FALLBACK = {
    "Açougue e Peixaria": ["carne", "carne moida", "picanha", "alcatra", "patinho", "acem", "coxao", "maminha", "fraldinha", "contrafile", "bisteca", "costela", "lombo", "pernil", "linguica", "salsicha", "frango", "peito de frango", "sobrecoxa", "peixe", "tilapia", "salmao", "camarao", "bacalhau"],
    "Frios e Laticínios": ["queijo", "mussarela", "requeijao", "cream cheese", "presunto", "peito de peru", "mortadela", "salame", "manteiga", "margarina", "iogurte", "danone", "creme de leite", "leite condensado", "nata", "ricota"],
    "Padaria": ["pao", "pao de forma", "pao frances", "bisnaguinha", "bolo", "torta", "croissant", "broa", "rosquinha", "torrada", "panetone"],
    "Higiene Pessoal": ["papel higienico", "sabonete", "shampoo", "xampu", "condicionador", "creme dental", "pasta de dente", "escova de dente", "fio dental", "desodorante", "absorvente", "fralda", "barbeador", "lenco umedecido", "cotonete", "hidratante"],
    "Limpeza": ["agua sanitaria", "detergente", "sabao", "sabao em po", "sabao liquido", "desinfetante", "amaciante", "esponja", "palha de aco", "bombril", "alvejante", "limpador", "multiuso", "saco de lixo", "vassoura", "rodo", "pano de chao", "alcool"],
    "Pet Shop": ["racao", "petisco", "sache", "areia higienica", "tapete higienico", "coleira"],
    "Utilidades Domésticas": ["papel aluminio", "papel toalha", "filme pvc", "guardanapo", "vela", "fosforo", "lampada", "pilha", "copo descartavel"],
    "Bebidas": ["agua", "agua mineral", "refrigerante", "coca", "guarana", "suco", "cerveja", "vinho", "leite", "cafe", "cha", "energetico", "achocolatado", "nescau", "toddy", "agua de coco"],
    "Hortifruti": ["banana", "maca", "pera", "laranja", "tangerina", "uva", "mamao", "melancia", "melao", "abacaxi", "limao", "morango", "manga", "tomate", "cebola", "batata", "mandioca", "cenoura", "beterraba", "alface", "couve", "rucula", "pepino", "abobora", "chuchu", "pimentao", "alho", "brocolis"],
    "Alimentos": ["arroz", "feijao", "macarrao", "espaguete", "ovo", "ovos", "farinha", "trigo", "fuba", "acucar", "sal", "biscoito", "bolacha", "oleo", "azeite", "vinagre", "molho", "molho de tomate", "extrato de tomate", "ketchup", "maionese", "mostarda", "milho", "ervilha", "atum", "sardinha", "aveia", "granola", "chocolate", "pipoca"],
}


def normalizar_texto(texto):
    return "".join(c for c in unicodedata.normalize("NFD", str(texto).lower().strip()) if unicodedata.category(c) != "Mn")


REGRAS_CATEGORIA = sorted(
    [(re.compile(rf"\b{re.escape(normalizar_texto(p))}\b"), cat, len(normalizar_texto(p))) for cat, ps in CATEGORIAS_FALLBACK.items() for p in ps],
    key=lambda x: x[2],
    reverse=True,
)


# --- Segredos, HTTP e Supabase / Modo Offline ---
def ler_segredo(nome):
    if v := os.getenv(nome):
        return v.strip()
    try:
        if v := st.secrets.get(nome):
            return str(v).strip()
    except Exception:
        pass
    return ""


def modo_offline_forcado():
    return ler_segredo("LISTAI_OFFLINE").lower() in ("1", "true", "sim")


@st.cache_resource
def obter_config_supabase():
    url = re.sub(r"/rest/v1/?$", "", ler_segredo("SUPABASE_URL").rstrip("/"))
    key = ler_segredo("SUPABASE_KEY") or ler_segredo("SUPABASE_ANON_KEY")
    return (url, key) if (url.startswith("https://") and key) else (None, None)


def supabase_ativo():
    if modo_offline_forcado():
        return False
    return obter_config_supabase()[0] is not None


@st.cache_resource
def obter_http_session():
    import requests
    sess = requests.Session()
    sess.headers.update({
        "User-Agent": "ListaiApp/2.0 (https://listai.streamlit.app)",
        "Accept": "application/json",
    })
    return sess


def sb_req(method, tabela, params=None, json_data=None, extra_headers=None):
    url, key = obter_config_supabase()
    headers = {"apikey": key, "Content-Type": "application/json"}
    if key.startswith("eyJ"):
        headers["Authorization"] = f"Bearer {key}"
    if extra_headers:
        headers.update(extra_headers)
    try:
        resp = obter_http_session().request(method, f"{url}/rest/v1/{tabela}", headers=headers, params=params, json=json_data, timeout=8)
    except Exception as exc:
        raise RuntimeError("Sem conexão com a internet no momento. Verifique sua rede ou use o Modo Offline (LISTAI_OFFLINE=1).") from exc
    if not resp.ok:
        detalhe = ""
        try:
            err = resp.json()
            cod = err.get("code") or ""
            msg = err.get("message") or err.get("error") or ""
            detalhe = f"[{cod}] {msg}".strip() if cod else msg
        except Exception:
            detalhe = f"HTTP {resp.status_code}"
        if resp.status_code in (401, 403):
            raise RuntimeError(f"Chave do Supabase recusada (HTTP {resp.status_code}). Use a Secret key (sb_secret_...) ou service_role nos Secrets. {detalhe}")
        if resp.status_code == 404 or "PGRST205" in detalhe:
            raise RuntimeError(f"Tabela '{tabela}' não encontrada no Supabase. Execute o Script SQL no SQL Editor do Supabase. ({detalhe})")
        if "PGRST204" in detalhe or resp.status_code == 400:
            raise RuntimeError(f"Coluna ou regra faltando na tabela '{tabela}'. Execute o SQL de atualização no Supabase. ({detalhe})")
        raise RuntimeError(f"Erro no Supabase (HTTP {resp.status_code}): {detalhe}")
    return resp.json() if resp.text.strip() else None


def obter_usuarios_admin():
    admins = {"admin"}
    if env := ler_segredo("LISTAI_ADMINS"):
        admins.update(a.strip().lower() for a in env.split(",") if a.strip())
    try:
        sec = st.secrets.get("ADMIN_USERS", [])
        if isinstance(sec, str):
            admins.update(a.strip().lower() for a in sec.split(",") if a.strip())
        elif isinstance(sec, (list, tuple, set)):
            admins.update(str(a).strip().lower() for a in sec if str(a).strip())
    except Exception:
        pass
    return admins


def obter_api_key_gemini():
    if chave := ler_segredo("GEMINI_API_KEY"):
        return chave, "secrets"
    chave = st.session_state.get("gemini_api_key_usuario", "").strip()
    return (chave or None), ("perfil" if chave else "")


@st.cache_resource
def obter_gemini_client(api_key):
    from google import genai
    return genai.Client(api_key=api_key)


# --- Utilitários Gerais e Imagens ---
def ler_json(caminho, padrao):
    if os.path.exists(caminho) and os.path.getsize(caminho) > 0:
        try:
            with open(caminho, "r", encoding="utf-8") as f:
                return json.load(f)
        except json.JSONDecodeError:
            pass
    return padrao() if callable(padrao) else padrao


def salvar_json(caminho, dados):
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)


def obter_arquivo_usuario(usuario, nome_arquivo):
    u_norm = str(usuario or "usuario").strip().lower()
    slug = re.sub(r"[^a-z0-9_-]", "_", u_norm).strip("_") or "usuario"
    pasta = os.path.join(PASTA_DADOS_USUARIOS, f"{slug[:32]}_{hashlib.sha256(u_norm.encode()).hexdigest()[:8]}")
    os.makedirs(pasta, exist_ok=True)
    return os.path.join(pasta, nome_arquivo)


def formatar_reais(valor):
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def formatar_delta_reais(valor):
    return f"{'+' if valor >= 0 else '-'}{formatar_reais(abs(valor))}"


def formatar_distancia(metros):
    if metros is None:
        return ""
    m = int(metros)
    return f"{m} m" if m < 1000 else f"{m / 1000:.1f} km".replace(".", ",")


def obter_iniciais(nome):
    p = [x for x in str(nome or "").strip().split() if x]
    return "US" if not p else (p[0][:2].upper() if len(p) == 1 else (p[0][0] + p[-1][0]).upper())


def mascarar_email(email):
    e = str(email or "").strip()
    if "@" not in e:
        return "***"
    local, dom = e.split("@", 1)
    return f"{local[:2] if len(local) > 2 else local[:1]}***@{dom}"


def mascarar_telefone(tel):
    dig = re.sub(r"\D", "", str(tel or ""))
    return f"***-{dig[-4:]}" if len(dig) >= 4 else "***"


def fmt_qtd(v):
    return int(v) if float(v).is_integer() else v


def fmt_dt(dt):
    return dt.strftime("%d/%m/%Y") if pd.notna(dt) else "Sem data"


def rolar_para_topo():
    components.html(
        "<script>setTimeout(()=>{const d=window.parent.document,m=d.querySelector('[data-testid=\"stMain\"]')||d.querySelector('section.main');if(m)m.scrollTo({top:0,behavior:'smooth'});window.parent.scrollTo({top:0,behavior:'smooth'});},30);</script>",
        height=0,
    )


def rerun_fragmento():
    try:
        st.rerun(scope="fragment")
    except TypeError:
        st.rerun()


def limpar_estado_editor_foto():
    for k_ed in CHAVES_EDITOR_FOTO:
        st.session_state.pop(k_ed, None)


def limpar_estado_usuario(incluir_auth=False):
    chaves = {
        "aviso_voz", "aviso_voz_erro", "aviso_barcode", "ultimo_audio_hash", "ultimo_cupom_hash", "itens_foto_lidos",
        "ean_para_aprender", "msg_sucesso", "msg_foto_erro", "msg_limite_alerta", "gps_ultima_leitura", "gps_coords",
        "gps_regiao", "gps_mercados", "gps_detalhes", "gps_raio_atual", "gps_usuario_owner",
        "sel_reg_compra", "sel_merc_compra", "regiao_para_selecionar", "merc_para_selecionar",
        "input_nova_regiao", "res_manual", "ultima_foto_hash", "foto_versao", "edit_compra_idx",
        "edit_hist_idx", "valor_categoria", "compra_ativa", "compra_sessao_ids", "compra_ativa_merc", "compra_ativa_regiao",
        "mkt_limite_exib", "db_limite_mercs", "leitor_pix_modo", "_voz_v2_last_ts",
        "_checklist_reabertos", "_checklist_reabertos_owner", "_ss_ean_cache",
        "_ss_perfil", "_ss_perfil_owner", "_ss_compras_df", "_ss_compras_proc",
        "_ss_compras_owner", "_ss_compras_ver", "_ss_compras_proc_ver",
        "_ss_pre_lista_df", "_ss_pre_lista_owner", "_ss_foto_b64", "_ss_foto_owner", "_ss_favoritos",
        *CHAVES_EDITOR_FOTO,
    }
    if incluir_auth:
        st.session_state.update({"autenticado": False, "usuario_logado": ""})
        chaves.update({"modo_login", "rec_usuario", "msg_login_ok", "gemini_api_key_usuario", "pagina_atual", "pagina_anterior"})
    for k in list(st.session_state.keys()):
        if k.startswith(("num_lim_", "chk_bloq_", "up_foto_", "audio_zap_", "voz_gravador_v2_", "up_cupom_", "cam_cupom_", "chk_foto_item_", "nfce_in_", "ean_in_", "chk_pre_")) or k in chaves:
            st.session_state.pop(k, None)


def preparar_imagem_base(raw_bytes, max_lado=640, quality=86, melhorar_contraste=False):
    if len(raw_bytes) > MAX_FOTO_BYTES:
        raise ValueError("Imagem muito grande (máximo 25 MB).")
    try:
        from PIL import Image, ImageFile, ImageOps
        Image.MAX_IMAGE_PIXELS = 120_000_000
        ImageFile.LOAD_TRUNCATED_IMAGES = True
        try:
            import pillow_heif
            pillow_heif.register_heif_opener()
        except ImportError:
            pass

        with Image.open(io.BytesIO(raw_bytes)) as img_aberta:
            if getattr(img_aberta, "format", "") == "JPEG":
                try:
                    img_aberta.draft("RGB", (max_lado, max_lado))
                except Exception:
                    pass
            img_aberta.load()
            try:
                img = ImageOps.exif_transpose(img_aberta)
            except Exception:
                img = img_aberta.copy()

            if img.mode in ("RGBA", "LA", "PA", "RGBa") or (img.mode == "P" and "transparency" in img.info):
                rgba = img.convert("RGBA")
                fundo = Image.new("RGB", rgba.size, (255, 255, 255))
                fundo.paste(rgba, mask=rgba.split()[-1])
                img = fundo
            elif img.mode != "RGB":
                img = img.convert("RGB")

            resample = getattr(getattr(Image, "Resampling", Image), "LANCZOS", Image.BICUBIC)
            img.thumbnail((max_lado, max_lado), resample)
            if melhorar_contraste:
                try:
                    img = ImageOps.autocontrast(img, cutoff=1)
                except Exception:
                    pass
            buf = io.BytesIO()
            img.save(buf, format="JPEG", quality=quality)
            return buf.getvalue()
    except ImportError:
        return None
    except Exception:
        raise ValueError("Não foi possível abrir essa foto. Tente outra imagem (JPG, PNG ou WEBP).")


@st.cache_data(show_spinner=False, max_entries=6)
def gerar_foto_ajustada(orig_bytes, modo="Preencher", zoom=1.0, pos_x=0, pos_y=0, rotacao=0):
    from PIL import Image, ImageFilter
    with Image.open(io.BytesIO(orig_bytes)) as im:
        img = im.convert("RGB")
    if rotacao:
        img = img.rotate(-int(rotacao), expand=True)
    resample = getattr(getattr(Image, "Resampling", Image), "BILINEAR", Image.BICUBIC)

    if modo == "Encaixar inteira":
        lado = min(img.size)
        l, t = (img.width - lado) // 2, (img.height - lado) // 2
        fundo = img.crop((l, t, l + lado, t + lado)).resize((64, 64), resample).filter(ImageFilter.GaussianBlur(4)).resize((200, 200), resample)
        frente = img.copy()
        frente.thumbnail((200, 200), resample)
        fundo.paste(frente, ((200 - frente.width) // 2, (200 - frente.height) // 2))
        final = fundo
    else:
        lado_base = min(img.size)
        lado = max(32, int(lado_base / max(1.0, float(zoom))))
        max_dx, max_dy = max(0, (img.width - lado) // 2), max(0, (img.height - lado) // 2)
        cx = img.width // 2 + int((pos_x / 100.0) * max_dx)
        cy = img.height // 2 + int((pos_y / 100.0) * max_dy)
        l = max(0, min(img.width - lado, cx - lado // 2))
        t = max(0, min(img.height - lado, cy - lado // 2))
        final = img.crop((l, t, l + lado, t + lado)).resize((200, 200), resample)

    buf = io.BytesIO()
    final.save(buf, format="JPEG", quality=84)
    return buf.getvalue()