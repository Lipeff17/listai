import base64
from datetime import date
import hashlib
import html
import json
import os
import re
import urllib.parse

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

try:
    from streamlit_geolocation import streamlit_geolocation
except ImportError:
    streamlit_geolocation = None

st.set_page_config(page_title="Listaí — Preços e Compras", page_icon="🛒", layout="wide", initial_sidebar_state="collapsed")

from config import (
    ANUNCIOS_PADRAO,
    COLUNAS,
    COLUNAS_COMUNIDADE,
    ESTILO_CSS,
    EXTENSOES_FOTO,
    ICONES_CATEGORIA,
    LISTA_CATEGORIAS,
    LOGO_SVG,
    NAV_ITENS,
    PAGINAS,
    PAGINA_PERFIL,
    PERGUNTAS_SEGURANCA,
    RAIO_LABELS,
    RAIO_OPCOES,
    carregar_texto_termos,
    fmt_dt,
    fmt_qtd,
    formatar_delta_reais,
    formatar_distancia,
    formatar_reais,
    gerar_foto_ajustada,
    ler_segredo,
    limpar_estado_editor_foto,
    limpar_estado_usuario,
    mascarar_email,
    mascarar_telefone,
    modo_offline_forcado,
    normalizar_texto,
    obter_api_key_gemini,
    obter_arquivo_usuario,
    obter_iniciais,
    obter_usuarios_admin,
    preparar_imagem_base,
    rerun_fragmento,
    rolar_para_topo,
    supabase_ativo,
)
from dados import (
    adicionar_itens_pre_lista,
    analisar_evolucao_produto,
    atualizar_campos_perfil,
    atualizar_compra_usuario,
    atualizar_item_pre_lista,
    buscar_supermercados_por_regiao,
    buscar_usuario_unico,
    calcular_cesta_dividida,
    calcular_ranking_precos_mercados,
    carregar_anuncios_cadastrados,
    carregar_comunidade_ordenada,
    carregar_favoritos,
    carregar_foto_original_bytes,
    carregar_foto_perfil_base64,
    carregar_mercados,
    carregar_orcamento_mensal,
    carregar_pre_lista,
    carregar_preferencias_gps,
    classificar_selo_preco,
    comparar_lista_nos_mercados,
    consultar_overpass_mercados,
    copiar_itens_para_familia,
    criar_novo_usuario,
    definir_grupo_lista,
    definir_item_reaberto_checklist,
    detectar_alertas_oferta,
    excluir_compras_usuario,
    excluir_conta_usuario,
    exportar_backup_usuario_json,
    gerar_codigo_familia,
    gerar_hash_senha,
    importar_backup_usuario_json,
    limpar_comunidade,
    listar_produtos_evolucao,
    listar_usuarios_admin,
    localizar_itens_lista_na_compra_mes,
    montar_lista_mercados_classificada,
    obter_compras_com_datas,
    obter_dono_lista,
    obter_gasto_mes_atual,
    obter_grupo_lista_atual,
    obter_ids_compra_mercado_dia,
    obter_ids_reabertos_checklist,
    obter_perfil_atual,
    obter_resumo_ultima_compra_hoje,
    processar_leitura_gps,
    registrar_varios_mercados,
    remover_anuncio_admin,
    remover_foto_perfil,
    remover_pre_lista,
    resumir_mercados,
    retornar_checklist_para_pendente,
    salvar_anuncio_admin,
    salvar_compra_usuario,
    salvar_favoritos,
    salvar_foto_perfil_final,
    salvar_orcamento_mensal,
    salvar_preco_comunidade,
    salvar_preferencias_gps,
    salvar_usuario_unico,
    selecionar_anuncio_inteligente,
    sincronizar_compra_na_lista,
    usuario_ja_existe,
    validar_codigo_familia,
    verificar_senha,
)
from ia_leitor import (
    identificar_categoria,
    reconhecer_produto_por_voz,
    renderizar_gravador_voz_v2,
    renderizar_leitor_pix,
)

st.markdown(ESTILO_CSS, unsafe_allow_html=True)
_st_fragment = getattr(st, "fragment", lambda f: f)

_GPS_HTML = """
<div class="listai-gps-box">
  <button id="gps-btn" class="listai-gps-btn" type="button">📍 Ativar minha localização (GPS)</button>
  <div id="gps-msg" class="listai-gps-msg">Toque acima para encontrar os mercados perto de você.</div>
</div>
"""

_GPS_CSS = """
.listai-gps-box {
    width: 100%;
    font-family: system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif;
}
.listai-gps-btn {
    width: 100%;
    background: linear-gradient(125deg, #D91E2A 0%, #5E2B7A 52%, #0B4EA2 100%);
    color: #FFFFFF;
    border: none;
    border-radius: 13px;
    padding: 11px 16px;
    font-size: 14px;
    font-weight: 800;
    cursor: pointer;
    box-shadow: 0 6px 16px rgba(11, 78, 162, 0.20), 0 3px 8px rgba(217, 30, 42, 0.16);
    transition: transform 0.12s ease, opacity 0.15s ease;
}
.listai-gps-btn:active { transform: scale(0.98); }
.listai-gps-btn:disabled { opacity: 0.72; cursor: wait; }
.listai-gps-msg {
    margin-top: 6px;
    font-size: 12.5px;
    color: #475569;
    line-height: 1.35;
}
"""

_GPS_JS = r"""
export default function (component) {
  const { parentElement, setTriggerValue } = component;
  const btn = parentElement.querySelector("#gps-btn");
  const msg = parentElement.querySelector("#gps-msg");
  if (!btn) return;

  function enviarPos(pos) {
    btn.disabled = false;
    btn.textContent = "📍 Localização obtida!";
    if (msg) msg.textContent = "Buscando supermercados próximos...";
    setTriggerValue("coords", {
      latitude: pos.coords.latitude,
      longitude: pos.coords.longitude,
      ts: Date.now(),
    });
  }

  function tratarErro(err) {
    btn.disabled = false;
    btn.textContent = "📍 Ativar minha localização (GPS)";
    if (!msg) return;
    if (err && err.code === 1) {
      msg.textContent = "⚠️ Permissão negada. Libere a localização para o Listaí nas configurações do celular.";
    } else {
      msg.textContent = "⚠️ Não foi possível obter o GPS. Verifique se a Localização do celular está ligada.";
    }
  }

  btn.onclick = () => {
    if (!navigator.geolocation) {
      if (msg) msg.textContent = "⚠️ GPS não suportado neste aparelho.";
      return;
    }
    btn.disabled = true;
    btn.textContent = "📡 Localizando seu GPS...";
    if (msg) msg.textContent = "Aguarde alguns segundos...";

    navigator.geolocation.getCurrentPosition(
      enviarPos,
      (err) => {
        if (err && err.code === 3) {
          navigator.geolocation.getCurrentPosition(
            enviarPos,
            tratarErro,
            { enableHighAccuracy: false, timeout: 10000, maximumAge: 120000 }
          );
        } else {
          tratarErro(err);
        }
      },
      { enableHighAccuracy: true, timeout: 10000, maximumAge: 60000 }
    );
  };
}
"""

_BOTAO_GPS_V2 = (
    st.components.v2.component(
        "listai_botao_gps",
        html=_GPS_HTML,
        css=_GPS_CSS,
        js=_GPS_JS,
    )
    if hasattr(getattr(st, "components", None), "v2")
    else None
)


def renderizar_botao_gps(usuario_atual, key_prefix="mkt"):
    if _BOTAO_GPS_V2 is not None:
        res_gps = _BOTAO_GPS_V2(
            key=f"btn_gps_v2_{key_prefix}",
            on_coords_change=lambda: None,
        )
        coords = getattr(res_gps, "coords", None)
        if isinstance(coords, dict):
            ts = coords.get("ts")
            if ts and ts != st.session_state.get(f"_gps_v2_ts_{key_prefix}"):
                st.session_state[f"_gps_v2_ts_{key_prefix}"] = ts
                st.session_state.pop("gps_ultima_leitura", None)
                processar_leitura_gps(
                    {"latitude": coords.get("latitude"), "longitude": coords.get("longitude")},
                    usuario_atual,
                )
    elif streamlit_geolocation:
        processar_leitura_gps(streamlit_geolocation(), usuario_atual)
    else:
        st.warning("Localização indisponível neste navegador.")


def _abrir_ou_retomar_compra(usuario_atual, mercado, regiao="", df_c=None):
    merc_ok = str(mercado or "").strip()
    reg_ok = str(regiao or "").strip()
    if (
        st.session_state.get("compra_ativa")
        and st.session_state.get("compra_sessao_ids")
        and st.session_state.get("compra_ativa_merc")
        and normalizar_texto(st.session_state["compra_ativa_merc"]) != normalizar_texto(merc_ok)
    ):
        st.session_state["msg_limite_alerta"] = (
            f"🔒 Você já tem uma compra em andamento em **{st.session_state['compra_ativa_merc']}**. "
            f"Finalize essa compra antes de trocar para **{merc_ok}**."
        )
        st.session_state.update({"pagina_atual": PAGINAS[0], "rolar_topo": True})
        st.rerun()
        return

    if df_c is None:
        df_c, _ = obter_compras_com_datas(usuario_atual)
    if reg_ok and reg_ok != "-":
        registrar_varios_mercados(reg_ok, [merc_ok])
        st.session_state["regiao_para_selecionar"] = reg_ok
    ids_hoje = obter_ids_compra_mercado_dia(df_c, merc_ok)
    st.session_state.update({
        "merc_para_selecionar": merc_ok,
        "compra_ativa": True,
        "compra_ativa_merc": merc_ok,
        "compra_ativa_regiao": reg_ok if reg_ok and reg_ok != "-" else "",
        "compra_sessao_ids": ids_hoje,
        "pagina_atual": PAGINAS[0],
        "rolar_topo": True,
    })
    st.rerun()


# --- Tutorial, Termos & Tela de Login ---
def renderizar_tutorial_app(expandido=False):
    with st.expander("❓ Como usar o Listaí (Tutorial rápido)", expanded=expandido):
        st.markdown(
            """
* **🛒 Compra:** escolha o mercado e toque em **Iniciar Compra** (o mercado fica travado até você finalizar, evitando misturas!). Lance itens digitando, por **voz 🎤** ou pelo **📷 Leitor estilo Pix**.
* **🔄 Retomar compra:** saiu sem querer ou esqueceu um item? Na tela de Compra ou no Histórico você pode retomar a compra do dia no mesmo mercado.
* **📝 Lista & Retorno do Checklist:** itens comprados no mês recebem **✅ OK automático**, e você pode desmarcar qualquer item ou usar **🔄 Retornar todos** para uma nova compra.
* **🏆 Preços & 🔔 Alertas:** marque seus **⭐ Favoritos** e receba alertas automáticos quando estiverem abaixo da média na região.
* **📊 Gráficos & 🗺️ Mercados:** acompanhe gastos mensais, inflação por produto e o ranking dos mercados da **sua região**.
            """.strip()
        )


def renderizar_termos_app(expandido=False):
    with st.expander("📜 Termos de Uso e Privacidade", expanded=expandido):
        st.markdown(carregar_texto_termos())


def exibir_tela_login():
    st.session_state.setdefault("modo_login", "entrar")
    _, col_c, _ = st.columns([1, 1.8, 1])
    with col_c:
        st.markdown(
            f'<div class="listai-header"><div class="listai-header-top"><div class="listai-brand">{LOGO_SVG}<h1>Listaí</h1></div>'
            '<span class="listai-pill">v2.0 • PREÇOS E COMPRAS</span></div><p>Sua lista inteligente e os melhores preços da região.</p></div>',
            unsafe_allow_html=True,
        )
        st.info("ℹ️ **Versão Beta gratuita:** o app é gratuito nos primeiros meses e poderá ter cobrança futura (você será avisado antes).")
        with st.container(border=True):
            modo = st.session_state["modo_login"]
            if modo == "entrar":
                st.subheader("🔐 Entrar")
                if msg_ok := st.session_state.pop("msg_login_ok", None):
                    st.success(msg_ok)
                with st.form("form_login", border=False):
                    u_in = st.text_input("Usuário", placeholder="Seu usuário")
                    s_in = st.text_input("Senha", type="password", placeholder="Sua senha")
                    if st.form_submit_button("Entrar", type="primary", use_container_width=True):
                        u = (u_in or "").strip().lower()
                        s_val = s_in or ""
                        reg = None
                        teve_erro = False
                        try:
                            reg = buscar_usuario_unico(u, colunas="usuario,senha_hash,nome")
                        except Exception as erro_sb:
                            st.error(f"⚠️ {erro_sb}")
                            teve_erro = True
                        if not teve_erro:
                            if isinstance(reg, dict) and verificar_senha(s_val, reg.get("hash", "")):
                                st.session_state.update({"autenticado": True, "usuario_logado": u, "nome_usuario": reg.get("nome", u)})
                                st.session_state.pop("modo_login", None)
                                st.rerun()
                            else:
                                st.error("Usuário ou senha incorretos.")

                with st.container(key="kpi_2cols_login"):
                    c_esq, c_cad = st.columns(2)
                    if c_esq.button("🔑 Esqueci a senha", use_container_width=True):
                        st.session_state.pop("rec_usuario", None)
                        st.session_state["modo_login"] = "recuperar"
                        st.rerun()
                    if c_cad.button("📝 Criar conta", use_container_width=True):
                        st.session_state["modo_login"] = "cadastro"
                        st.rerun()

            elif modo == "recuperar":
                st.subheader("🔑 Lembrar / Recuperar Senha")
                with st.form("form_buscar_rec", border=False):
                    rec_in = st.text_input("Digite seu usuário", value=st.session_state.get("rec_usuario", ""), placeholder="Ex: maria")
                    if st.form_submit_button("🔍 Buscar conta", use_container_width=True):
                        u_limpo = (rec_in or "").strip().lower()
                        if not u_limpo:
                            st.warning("Informe seu usuário.")
                        else:
                            st.session_state["rec_usuario"] = u_limpo
                            st.rerun()

                if rec_u := st.session_state.get("rec_usuario"):
                    reg = None
                    teve_erro = False
                    try:
                        reg = buscar_usuario_unico(rec_u, colunas="usuario,senha_hash,nome,email,telefone,lembrete,pergunta_seg,resposta_seg_hash")
                    except Exception as erro_sb:
                        st.error(f"⚠️ {erro_sb}")
                        teve_erro = True
                    if not teve_erro:
                        if not isinstance(reg, dict):
                            st.error(f"Usuário **@{html.escape(rec_u)}** não encontrado.")
                        else:
                            if lembrete := str(reg.get("lembrete", "")).strip():
                                st.info(f"💡 **Lembrete da sua senha:** {lembrete}")
                            else:
                                st.caption("Esta conta não tem um lembrete de senha salvo.")

                            tel_limpo = re.sub(r"\D", "", str(reg.get("telefone", "")))
                            metodos = [m for cond, m in [
                                (bool(reg.get("pergunta_seg") and reg.get("resposta_seg_hash")), "Pergunta secreta"),
                                (bool(str(reg.get("email", "")).strip()), "E-mail cadastrado"),
                                (len(tel_limpo) >= 8, "WhatsApp cadastrado"),
                            ] if cond]

                            if not metodos:
                                st.warning("Esta conta não possui pergunta secreta, e-mail ou WhatsApp cadastrados.")
                            else:
                                st.divider()
                                st.markdown("**🔄 Não lembrou? Redefina sua senha:**")
                                metodo = st.radio("Confirmar usando:", metodos, horizontal=True, key="rec_metodo_verif") if len(metodos) > 1 else metodos[0]
                                with st.form("form_redefinir_senha", border=False):
                                    if metodo == "Pergunta secreta":
                                        st.markdown(f"❓ **{html.escape(str(reg['pergunta_seg']))}**")
                                        verif_in = st.text_input("Sua resposta secreta")
                                    elif metodo == "E-mail cadastrado":
                                        verif_in = st.text_input(f"Confirme o e-mail ({mascarar_email(reg['email'])})")
                                    else:
                                        verif_in = st.text_input(f"Confirme o WhatsApp ({mascarar_telefone(reg['telefone'])})")

                                    ns1, ns2 = st.columns(2)
                                    nova_s = ns1.text_input("Nova senha *", type="password", placeholder="Mín. 8 caracteres")
                                    conf_s = ns2.text_input("Confirmar senha *", type="password", placeholder="Repita a senha")
                                    if st.form_submit_button("✅ Salvar nova senha", type="primary", use_container_width=True):
                                        v_txt = verif_in or ""
                                        ns_txt = nova_s or ""
                                        cf_txt = conf_s or ""
                                        ok_v = (
                                            verificar_senha(normalizar_texto(v_txt), reg["resposta_seg_hash"]) if metodo == "Pergunta secreta"
                                            else (v_txt.strip().lower() == str(reg.get("email", "")).strip().lower() if metodo == "E-mail cadastrado"
                                                  else re.sub(r"\D", "", v_txt) == tel_limpo)
                                        )
                                        if not ok_v:
                                            st.error("Os dados de confirmação não conferem.")
                                        elif len(ns_txt) < 8:
                                            st.warning("A nova senha deve ter no mínimo 8 caracteres.")
                                        elif ns_txt != cf_txt:
                                            st.error("As senhas não coincidem.")
                                        else:
                                            try:
                                                atualizar_campos_perfil(rec_u, senha_hash=gerar_hash_senha(ns_txt))
                                                st.session_state.pop("rec_usuario", None)
                                                st.session_state.update({"modo_login": "entrar", "msg_login_ok": f"Senha de **{rec_u}** redefinida! Já pode entrar."})
                                                st.rerun()
                                            except Exception as erro_sb:
                                                st.error(f"⚠️ {erro_sb}")

                st.divider()
                if st.button("← Voltar para Entrar", use_container_width=True):
                    st.session_state.pop("rec_usuario", None)
                    st.session_state["modo_login"] = "entrar"
                    st.rerun()

            else:
                st.subheader("📝 Criar Conta")
                with st.form("form_cadastro", border=False):
                    nome_p = st.text_input("Nome completo *", placeholder="Ex: Maria Silva")
                    c1, c2 = st.columns(2)
                    email_p = c1.text_input("E-mail (opcional)", placeholder="maria@email.com")
                    tel_p = c2.text_input("WhatsApp (opcional)", placeholder="(11) 99999-9999")
                    cid_p = st.text_input("Cidade / Bairro (opcional)", placeholder="Ex: Campinas - Centro")
                    a1, a2 = st.columns(2)
                    novo_u = a1.text_input("Usuário *", placeholder="Ex: maria")
                    nova_s = a2.text_input("Senha *", type="password", placeholder="Mín. 8 caracteres")
                    st.caption("💡 **Para lembrar ou recuperar sua senha caso esqueça:**")
                    lemb_p = st.text_input("Lembrete / dica da senha (opcional)", placeholder="Ex: Nome do pet + ano")
                    s1, s2 = st.columns(2)
                    perg_p = s1.selectbox("Pergunta secreta (opcional)", PERGUNTAS_SEGURANCA)
                    resp_p = s2.text_input("Resposta secreta (opcional)", placeholder="Ex: Rex")
                    aceite_termos = st.checkbox("Li e concordo com os Termos de Uso e Política de Privacidade *", value=False)

                    if st.form_submit_button("✅ Criar conta e entrar", type="primary", use_container_width=True):
                        nome_ok = (nome_p or "").strip()
                        u_raw = (novo_u or "").strip().lower()
                        s_raw = nova_s or ""
                        nl = re.sub(r"[^a-z0-9._-]", "", u_raw)
                        if not aceite_termos:
                            st.warning("Marque que leu e concorda com os Termos de Uso abaixo para criar a conta.")
                        elif len(nome_ok) < 2:
                            st.warning("Digite seu nome completo.")
                        elif len(nl) < 2 or nl != u_raw:
                            st.warning("Usuário deve ter pelo menos 2 caracteres (letras, números, . _ -).")
                        elif len(s_raw) < 8:
                            st.warning("A senha deve ter pelo menos 8 caracteres.")
                        else:
                            try:
                                if usuario_ja_existe(nl):
                                    st.error(f"O usuário **@{html.escape(nl)}** já existe. Escolha outro nome de usuário.")
                                else:
                                    novo_reg = {
                                        "tipo": "senha",
                                        "hash": gerar_hash_senha(s_raw),
                                        "nome": nome_ok,
                                        "email": (email_p or "").strip(),
                                        "telefone": (tel_p or "").strip(),
                                        "cidade": (cid_p or "").strip(),
                                        "lembrete": (lemb_p or "").strip(),
                                        "criado_em": date.today().isoformat(),
                                    }
                                    if (resp_p or "").strip():
                                        novo_reg.update({"pergunta_seg": perg_p, "resposta_seg_hash": gerar_hash_senha(normalizar_texto(resp_p))})
                                    criar_novo_usuario(nl, novo_reg)
                                    st.session_state.update({"autenticado": True, "usuario_logado": nl, "nome_usuario": nome_ok, "msg_sucesso": f"Conta criada! Bem-vindo(a), **{nome_ok}**."})
                                    st.session_state.pop("modo_login", None)
                                    st.rerun()
                            except ValueError as err_dup:
                                st.error(f"❌ {err_dup}")
                            except Exception as erro_sb:
                                st.error(f"⚠️ {erro_sb}")
                st.divider()
                if st.button("← Já tenho conta (Voltar)", use_container_width=True):
                    st.session_state["modo_login"] = "entrar"
                    st.rerun()

        renderizar_tutorial_app()
        renderizar_termos_app()
        with st.container(key="kpi_2cols_login_links"):
            c_priv, c_excl = st.columns(2)
            if c_priv.button("📜 Privacidade", use_container_width=True, key="btn_login_priv"):
                st.query_params["privacidade"] = "1"
                st.rerun()
            if c_excl.button("🗑️ Excluir conta", use_container_width=True, key="btn_login_excl"):
                st.query_params["excluir_conta"] = "1"
                st.rerun()


def exibir_paginas_publicas_loja():
    qp = st.query_params
    eh_priv = "privacidade" in qp or "termos" in qp or qp.get("page") == "privacidade"
    eh_excl = "excluir_conta" in qp or qp.get("page") == "excluir_conta"
    if not eh_priv and not eh_excl:
        return

    _, col_c, _ = st.columns([1, 1.8, 1])
    with col_c:
        st.markdown(
            f'<div class="listai-header"><div class="listai-header-top"><div class="listai-brand">{LOGO_SVG}<h1>Listaí</h1></div>'
            '<span class="listai-pill">PRIVACIDADE E DADOS</span></div><p>Transparência e controle sobre sua conta no aplicativo Listaí.</p></div>',
            unsafe_allow_html=True,
        )
        with st.container(border=True):
            if eh_priv:
                st.subheader("📜 Política de Privacidade e Termos de Uso — Listaí")
                st.markdown(carregar_texto_termos())
                st.divider()
                if st.button("🗑️ Ir para Exclusão de Conta e Dados", use_container_width=True):
                    st.query_params.clear()
                    st.query_params["excluir_conta"] = "1"
                    st.rerun()
            else:
                st.subheader("🗑️ Exclusão de Conta e Dados — Listaí")
                st.markdown(
                    """
**Aplicativo:** Listaí — Preços e Compras  

**Como excluir sua conta e seus dados:**
1. **Pelo aplicativo:** acesse sua conta, toque em **👤 Perfil** (canto superior direito), abra **🗑️ Excluir minha conta e dados**, digite sua senha e confirme.
2. **Por esta página da Web (mesmo sem o app instalado):** preencha seu usuário e senha abaixo e confirme a exclusão definitiva.

**Quais dados são excluídos e prazo:**
* **Excluídos imediata e permanentemente:** conta de acesso (usuário e senha), dados de perfil (nome, e-mail, WhatsApp, cidade, foto de perfil e lembrete/pergunta de segurança), histórico de compras, lista pessoal, favoritos, orçamento mensal e coordenadas de localização GPS.
* **Prazo de retenção:** **0 dias (exclusão imediata)** — nenhum dado pessoal identificável é mantido após a confirmação.
* **Dados mantidos sem vínculo pessoal:** preços já compartilhados no Banco de Preços da Comunidade permanecem apenas de forma anônima/agregada, e listas compartilhadas de família (`CASA-XXXXXX`) permanecem acessíveis somente para os demais membros ativos.
                    """.strip()
                )
                st.divider()
                st.warning("A exclusão abaixo é **definitiva** e não pode ser desfeita.")
                with st.form("form_excluir_conta_web", border=False):
                    u_del = st.text_input("Usuário", placeholder="Seu usuário")
                    s_del = st.text_input("Senha", type="password", placeholder="Sua senha")
                    ok_del = st.checkbox("Confirmo que desejo excluir permanentemente minha conta no Listaí e todos os meus dados pessoais", value=False)
                    if st.form_submit_button("🗑️ Excluir conta permanentemente", type="primary", use_container_width=True):
                        u_limpo = (u_del or "").strip().lower()
                        s_limpa = s_del or ""
                        if not ok_del:
                            st.warning("Marque a caixa de confirmação acima.")
                        elif not u_limpo or not s_limpa:
                            st.warning("Informe seu usuário e senha.")
                        else:
                            try:
                                reg = buscar_usuario_unico(u_limpo, colunas="usuario,senha_hash")
                                if not isinstance(reg, dict) or not verificar_senha(s_limpa, reg.get("hash", "")):
                                    st.error("Usuário ou senha incorretos.")
                                else:
                                    excluir_conta_usuario(u_limpo)
                                    if st.session_state.get("usuario_logado") == u_limpo:
                                        limpar_estado_usuario(incluir_auth=True)
                                    st.success(f"A conta **@{html.escape(u_limpo)}** e todos os seus dados foram excluídos permanentemente.")
                            except Exception as err_del:
                                st.error(f"⚠️ {err_del}")

                with st.container(key="kpi_2cols_excl_links"):
                    b_rec, b_prv = st.columns(2)
                    if b_rec.button("🔑 Esqueci minha senha", use_container_width=True):
                        st.query_params.clear()
                        st.session_state["modo_login"] = "recuperar"
                        st.rerun()
                    if b_prv.button("📜 Ver Privacidade", use_container_width=True):
                        st.query_params.clear()
                        st.query_params["privacidade"] = "1"
                        st.rerun()

                if email_sup := ler_segredo("SUPORTE_EMAIL"):
                    st.caption(f"Precisa de ajuda para excluir sua conta? Contato: **{email_sup}**")

        if st.button("← Voltar para o Listaí", use_container_width=True):
            st.query_params.clear()
            st.rerun()
    st.stop()


# --- Componentes Compartilhados ---
def avatar_html(nome, usuario, tamanho=48, solido=False):
    if foto := carregar_foto_perfil_base64(usuario):
        borda = "border: 2px solid rgba(255, 255, 255, 0.9);" if solido else ""
        return f'<img src="data:{foto[1]};base64,{foto[0]}" class="listai-avatar-img" style="width:{tamanho}px;height:{tamanho}px;{borda}" alt="Foto">'
    classe = "listai-avatar-solid" if solido else "listai-avatar"
    return f'<div class="{classe}" style="width:{tamanho}px;height:{tamanho}px;font-size:{max(14, int(tamanho * 0.36))}px;">{html.escape(obter_iniciais(nome))}</div>'


def exibir_banner_anuncio_topo():
    if modo_offline_forcado():
        return
    script_secret = ler_segredo("AD_BANNER_HTML")
    cadastrados, _ = carregar_anuncios_cadastrados()
    script_ad = next((a["script_html"] for a in cadastrados if a.get("script_html")), "")
    tag_cpm = script_secret or script_ad

    if tag_cpm:
        components.html(f"<div style='margin:0;padding:0;display:flex;justify-content:center;align-items:center;overflow:hidden;'>{tag_cpm}</div>", height=90, scrolling=False)
        return

    pool = [a for a in cadastrados if str(a.get("url", "")).startswith("https://")] or ANUNCIOS_PADRAO
    cards_html = []
    for ad in pool[:8]:
        url = html.escape(ad["url"])
        disc = ad.get("desconto") or ("OFERTA" if not ad.get("cupom") else ad["cupom"][:8])
        img_u, tit_c = ad.get("imagem_url", ""), html.escape(ad["titulo"])
        corpo = f'<img src="{html.escape(img_u)}" alt="{tit_c}" loading="lazy">' if img_u.startswith("https://") else f'<div class="listai-top-ad-fallback">{tit_c}</div>'
        cards_html.append(f'<a class="listai-top-ad-card" href="{url}" target="_blank" rel="noopener noreferrer" title="{tit_c}"><span class="listai-top-ad-disc">{html.escape(disc)}</span>{corpo}</a>')

    destaque = pool[0]
    cards_html.append(
        f'<a class="listai-top-ad-store" href="{html.escape(destaque["url"])}" target="_blank" rel="noopener noreferrer">'
        f'<span class="listai-top-ad-info">ⓘ</span><div class="listai-top-ad-store-name">{html.escape((destaque.get("texto_botao") or "Ofertas")[:16])}</div>'
        '<div class="listai-top-ad-store-cta">Abrir ↗</div></a>'
    )
    st.markdown(f'<div class="listai-top-ad-wrap"><div class="listai-top-ad-strip">{"".join(cards_html)}</div></div>', unsafe_allow_html=True)


def exibir_rodape_anuncio(gps_regiao):
    if modo_offline_forcado():
        return
    ad, motivo = selecionar_anuncio_inteligente(gps_regiao, st.session_state.get("pagina_atual", ""))
    url = ad["url"] if str(ad["url"]).startswith("https://") else "https://"
    cupom_html = f'<span class="listai-ad-cupom">🏷️ Cupom: {html.escape(ad["cupom"])}</span>' if ad.get("cupom") else ""
    with st.container(border=True):
        c1, c2 = st.columns([4, 1], vertical_alignment="center")
        c1.markdown(
            f'<span class="listai-ad-badge">{html.escape(motivo)}</span>'
            f'<strong>{html.escape(ad["titulo"])}</strong> — {html.escape(ad["descricao"])}{cupom_html}',
            unsafe_allow_html=True,
        )
        c2.link_button(ad["texto_botao"], url, use_container_width=True)


def renderizar_topo_nubank(nome_usuario, usuario_atual, gps_regiao):
    p_nome = nome_usuario.strip().split()[0] if nome_usuario.strip() else usuario_atual
    sub_reg = f"📍 {gps_regiao}" if gps_regiao else ("📴 Modo Offline Local" if not supabase_ativo() else "Lista inteligente e menor preço")
    no_perfil = st.session_state["pagina_atual"] == PAGINA_PERFIL

    with st.container(key="topo_nubank"):
        c_user, c_btn = st.columns([5, 1])
        c_user.markdown(
            f'<div class="listai-nu-user">{avatar_html(nome_usuario, usuario_atual, 44)}'
            f'<div class="listai-nu-texts"><div class="listai-nu-brand">Listaí • v2.0</div>'
            f'<div class="listai-nu-hello">Olá, {html.escape(p_nome)}</div>'
            f'<div class="listai-nu-sub">{html.escape(sub_reg)}</div></div></div>',
            unsafe_allow_html=True,
        )
        with c_btn:
            if no_perfil and st.button("← Voltar", key="nu_btn_voltar"):
                st.session_state.update({"pagina_atual": st.session_state.get("pagina_anterior", PAGINAS[0]), "rolar_topo": True})
                st.rerun()
            elif not no_perfil and st.button("👤 Perfil", key="nu_btn_perfil"):
                st.session_state.update({"pagina_anterior": st.session_state["pagina_atual"], "pagina_atual": PAGINA_PERFIL, "rolar_topo": True})
                st.rerun()


def renderizar_barra_navegacao():
    with st.container(key="barra_navegacao"):
        for idx, (col, (ico, txt), pag) in enumerate(zip(st.columns(len(NAV_ITENS), gap="small"), NAV_ITENS, PAGINAS)):
            ativo = st.session_state["pagina_atual"] == pag
            if col.button(f"{ico}\n{txt}", key=f"top_nav_{idx}", type="primary" if ativo else "secondary", use_container_width=True) and not ativo:
                st.session_state.update({"pagina_atual": pag, "rolar_topo": True})
                st.rerun()


def renderizar_config_orcamento(usuario, pref):
    orc = carregar_orcamento_mensal(usuario)
    with st.form(f"form_orc_{pref}", border=False):
        novo_lim = st.number_input("Limite de compras no mês (R$)", min_value=0.0, value=float(orc["limite"]), step=50.0, format="%.2f", help="Deixe R$ 0,00 para desativar.", key=f"num_lim_{pref}")
        bloq = st.checkbox("Bloquear novas compras se ultrapassar o limite", value=bool(orc["bloquear"]), key=f"chk_bloq_{pref}")
        if st.form_submit_button("💾 Salvar limite", use_container_width=True):
            lim_ok = float(novo_lim or 0.0)
            salvar_orcamento_mensal(lim_ok, bloq, usuario)
            st.session_state["msg_sucesso"] = "Limite mensal desativado." if lim_ok <= 0 else f"Limite mensal salvo: **{formatar_reais(lim_ok)}**."
            st.rerun()


def renderizar_painel_limite_mensal(usuario, pref, expandir_config=False, gasto_mes=None):
    limite = float(carregar_orcamento_mensal(usuario)["limite"])
    if limite <= 0:
        with st.expander("🎯 Definir limite mensal (opcional)", expanded=expandir_config):
            renderizar_config_orcamento(usuario, pref)
        return
    gasto = obter_gasto_mes_atual(usuario, date.today().strftime("%Y-%m")) if gasto_mes is None else gasto_mes
    pct, rest = gasto / limite, limite - gasto
    with st.container(border=True):
        if rest < 0:
            st.error(f"🚨 **Limite ultrapassado!** {formatar_reais(gasto)} de {formatar_reais(limite)} (+{formatar_reais(abs(rest))}).")
        elif pct >= 0.80:
            st.warning(f"⚠️ **Limite ({int(pct * 100)}%):** {formatar_reais(gasto)} / {formatar_reais(limite)} · Resta {formatar_reais(rest)}.")
        else:
            st.success(f"🎯 **Limite ({int(pct * 100)}%):** {formatar_reais(gasto)} / {formatar_reais(limite)} · Resta {formatar_reais(rest)}.")
        st.progress(min(pct, 1.0))
        with st.expander("⚙️ Alterar limite mensal", expanded=expandir_config):
            renderizar_config_orcamento(usuario, pref)


def renderizar_editor_compra(df_c, idx_edit, state_key, usuario):
    if idx_edit not in df_c.index:
        st.session_state.pop(state_key, None)
        return
    r = df_c.loc[idx_edit]
    dt_p = pd.to_datetime(r.get("Data"), errors="coerce")
    cat_at = str(r.get("Categoria") or "Outros")
    with st.form(f"form_edit_{state_key}_{idx_edit}", border=True):
        st.markdown(f"**✏️ Editando:** {html.escape(str(r.get('Produto', '')))}")
        e_prod = st.text_input("Produto", value=str(r.get("Produto", "")))
        with st.container(key=f"edit_qp_{state_key}_{idx_edit}"):
            cq, cp = st.columns(2)
            e_qtd = cq.number_input("Qtd", min_value=1, value=max(1, int(float(r.get("Quantidade", 1) or 1))), step=1)
            with cp:
                with st.container(key=f"preco_limpo_ed_{state_key}_{idx_edit}"):
                    e_preco = st.number_input("Preço (R$)", min_value=0.01, value=max(0.01, float(r.get("Preço Unitário", 1.0) or 1.0)), step=0.01, format="%.2f")
        e_cat = st.selectbox("Categoria", LISTA_CATEGORIAS, index=LISTA_CATEGORIAS.index(cat_at) if cat_at in LISTA_CATEGORIAS else LISTA_CATEGORIAS.index("Outros"))
        e_merc = st.text_input("Supermercado", value=str(r.get("Supermercado", "")))
        e_dt = st.date_input("Data", value=dt_p.date() if pd.notna(dt_p) else date.today(), format="DD/MM/YYYY")

        with st.container(key=f"edit_btns_{state_key}_{idx_edit}"):
            b1, b2, b3 = st.columns(3)
            salvar = b1.form_submit_button("💾 Salvar", type="primary", use_container_width=True)
            excluir = b2.form_submit_button("🗑️ Excluir", use_container_width=True)
            cancelar = b3.form_submit_button("✖️ Fechar", use_container_width=True)

        if salvar:
            p_ok = (e_prod or "").strip()
            if not p_ok:
                st.warning("Informe o nome do produto.")
            else:
                dt_iso = e_dt.isoformat() if isinstance(e_dt, date) else date.today().isoformat()
                atualizar_compra_usuario(usuario, idx_edit, dt_iso, (e_merc or "").strip() or "Não informado", p_ok, e_cat, int(e_qtd or 1), float(e_preco or 0.01))
                st.session_state.pop(state_key, None)
                st.session_state["msg_sucesso"] = f"'{p_ok}' atualizado ({e_cat})!"
                st.rerun()
        elif excluir:
            excluir_compras_usuario(usuario, ids=[idx_edit])
            st.session_state.pop(state_key, None)
            st.session_state["msg_sucesso"] = "Item excluído da compra."
            st.rerun()
        elif cancelar:
            st.session_state.pop(state_key, None)
            st.rerun()


def renderizar_itens_compra_ativa(df_c, usuario, merc_atual, data_atual):
    sess_ids = [i for i in st.session_state.get("compra_sessao_ids", []) if i in df_c.index]
    st.session_state["compra_sessao_ids"] = sess_ids
    sub_df = df_c.loc[sess_ids].iloc[::-1] if sess_ids else pd.DataFrame(columns=COLUNAS)
    tot_atual = float(sub_df["Total"].sum()) if not sub_df.empty else 0.0
    qtd_atual = len(sub_df)
    merc_exib = merc_atual.strip() or "Supermercado"
    dt_obj = data_atual if isinstance(data_atual, date) else date.today()

    with st.container(border=True):
        st.markdown(
            f'<div class="listai-compra-banner"><div><div class="listai-compra-eyebrow">🛒 Compra em Andamento</div>'
            f'<div class="listai-compra-merc">🏪 {html.escape(merc_exib)}</div>'
            f'<div class="listai-compra-data">📅 {dt_obj.strftime("%d/%m/%Y")} • {qtd_atual} {"item" if qtd_atual == 1 else "itens"} no carrinho</div></div>'
            f'<div class="listai-compra-total-box"><div class="listai-compra-total-lbl">Total desta compra</div>'
            f'<div class="listai-compra-total-val">{formatar_reais(tot_atual)}</div></div></div>',
            unsafe_allow_html=True,
        )

        if (edit_idx := st.session_state.get("edit_compra_idx")) is not None:
            renderizar_editor_compra(df_c, edit_idx, "edit_compra_idx", usuario)

        if sub_df.empty:
            st.caption("Nenhum produto adicionado ainda nesta compra. Use o formulário acima!")
        else:
            with st.container(key="compra_grp_ativa"):
                for idx_r, rr in sub_df.iterrows():
                    cat_r = str(rr.get("Categoria") or "Outros")
                    ico_r = ICONES_CATEGORIA.get(cat_r, "📦")
                    c_info, c_ed = st.columns([6, 1])
                    c_info.markdown(
                        f'<div class="listai-rec-row"><div class="listai-rec-nome">{ico_r} {html.escape(str(rr["Produto"]))} (x{fmt_qtd(rr.get("Quantidade", 1))}) — {formatar_reais(float(rr.get("Total", 0.0)))}</div>'
                        f'<div class="listai-rec-meta">{html.escape(cat_r)} · {formatar_reais(float(rr.get("Preço Unitário", 0.0)))}/un</div></div>',
                        unsafe_allow_html=True,
                    )
                    if c_ed.button("✏️", key=f"btn_ed_ini_{idx_r}", help="Editar ou excluir", use_container_width=True):
                        st.session_state["edit_compra_idx"] = idx_r
                        st.rerun()

        st.divider()
        lbl_fin = "✅ Finalizar Compra (liberar troca de mercado)" if qtd_atual > 0 else "✖️ Sair / Trocar Supermercado"
        if st.button(lbl_fin, type="primary" if qtd_atual > 0 else "secondary", use_container_width=True, key="btn_finalizar_compra"):
            st.session_state.update({
                "compra_ativa": False, "compra_ativa_merc": "", "compra_ativa_regiao": "",
                "compra_sessao_ids": [], "valor_produto": "",
                "valor_quantidade": 1, "valor_preco": 1.00, "valor_categoria": "✨ Automática", "valor_supermercado": "",
            })
            st.session_state.pop("edit_compra_idx", None)
            st.session_state.pop("aviso_voz", None)
            st.session_state.pop("aviso_barcode", None)
            st.session_state.pop("itens_foto_lidos", None)
            st.session_state.pop("ultimo_cupom_hash", None)
            st.session_state.pop("ean_para_aprender", None)
            if qtd_atual > 0:
                st.session_state["msg_sucesso"] = f"Compra finalizada em **{merc_exib}**! {qtd_atual} {'item' if qtd_atual == 1 else 'itens'} • Total: **{formatar_reais(tot_atual)}** (salva no Histórico)."
            else:
                st.session_state["msg_sucesso"] = "Compra encerrada. Agora você pode escolher outro supermercado."
            st.rerun()


def renderizar_tabela_banco_precos(df_rows, min_por_prod, contar_merc_prod, mostrar_mercado=False):
    linhas_html = []
    for row in df_rows.to_dict("records"):
        prod = html.escape(str(row.get("Produto", "")))
        cat_r = str(row.get("Categoria") or "Outros")
        ico_r, dt_r = ICONES_CATEGORIA.get(cat_r, "📦"), fmt_dt(row.get("Data_dt"))
        p_u, p_norm = float(row.get("Preço Unitário", 0.0)), row.get("Prod_norm", "")
        p_min, qtd_m = float(min_por_prod.get(p_norm, p_u)), int(contar_merc_prod.get(p_norm, 1))
        diff = p_u - p_min

        if qtd_m <= 1:
            st_html, prc_cls = '<span class="listai-st-only">Único</span>', "listai-db-price"
        elif diff <= 0.01:
            st_html, prc_cls = '<span class="listai-st-best">🏆 Menor</span>', "listai-db-price listai-db-price-best"
        else:
            st_html, prc_cls = f'<span class="listai-st-up">+{formatar_reais(diff)}</span>', "listai-db-price"

        meta_itens = [f"{ico_r} {html.escape(cat_r)}", f"📅 {dt_r}"]
        if mostrar_mercado:
            meta_itens.insert(0, f"🏪 <strong>{html.escape(str(row.get('Supermercado') or 'Mercado'))}</strong> ({html.escape(str(row.get('Região') or '-'))})")

        linhas_html.append(
            f'<tr><td><div class="listai-db-prod">{prod}</div><div class="listai-db-meta">{" · ".join(meta_itens)}</div></td>'
            f'<td class="{prc_cls}">{formatar_reais(p_u)}</td><td class="listai-db-status">{st_html}</td></tr>'
        )

    st.markdown(
        '<div class="listai-db-wrap"><table class="listai-db-table">'
        '<thead><tr><th>Produto</th><th class="num">Preço</th><th class="num">Status</th></tr></thead>'
        f'<tbody>{"".join(linhas_html)}</tbody></table></div>',
        unsafe_allow_html=True,
    )


@_st_fragment
def renderizar_editor_foto_perfil(usuario, rascunho):
    with st.container(border=True):
        st.markdown("#### ✂️ Ajustar Foto do Perfil")
        modo_f = st.radio("Como encaixar:", ["🔍 Preencher círculo", "🖼️ Caber inteira"], horizontal=True, key="foto_ed_modo")
        if modo_f == "🔍 Preencher círculo":
            zoom_f = st.slider("🔎 Zoom", 1.0, 2.5, 1.0, 0.1, key="foto_ed_zoom")
            with st.container(key="foto_pos_row"):
                c_px, c_py = st.columns(2)
                pos_x = c_px.slider("⬅️ ➡️ Lado", -100, 100, 0, 5, key="foto_ed_px")
                pos_y = c_py.slider("⬆️ ⬇️ Altura", -100, 100, 0, 5, key="foto_ed_py")
        else:
            zoom_f, pos_x, pos_y = 1.0, 0, 0
        rot_f = st.radio("🔄 Girar:", [0, 90, 180, 270], horizontal=True, format_func=lambda g: f"{g}°", key="foto_ed_rot")

        prev_bytes = gerar_foto_ajustada(rascunho, modo=("Encaixar inteira" if modo_f == "🖼️ Caber inteira" else "Preencher"), zoom=zoom_f, pos_x=pos_x, pos_y=pos_y, rotacao=rot_f)
        prev_b64 = base64.b64encode(prev_bytes).decode("ascii")
        st.markdown(f'<div class="listai-foto-preview"><img src="data:image/jpeg;base64,{prev_b64}" alt="Prévia"></div>', unsafe_allow_html=True)

        with st.container(key="kpi_2cols_foto_ed"):
            s_col, c_col = st.columns(2)
            if s_col.button("✅ Salvar foto", type="primary", use_container_width=True, key="btn_salvar_foto_ed"):
                salvar_foto_perfil_final(usuario, rascunho, prev_bytes)
                limpar_estado_editor_foto()
                st.session_state["msg_sucesso"] = "Foto de perfil salva!"
                st.rerun()
            if c_col.button("✖️ Cancelar", use_container_width=True, key="btn_cancelar_foto_ed"):
                limpar_estado_editor_foto()
                st.rerun()


def _processar_upload_foto_perfil(f_up, usuario_atual):
    if f_up is None:
        return
    raw = f_up.getvalue()
    hf = hashlib.sha256(raw).hexdigest()
    if hf == st.session_state.get("ultima_foto_hash"):
        return
    try:
        base_bytes = preparar_imagem_base(raw)
        if base_bytes is None:
            ext = os.path.splitext(f_up.name.lower())[1].lstrip(".")
            ext = "jpg" if ext in ("jpeg", "jfif") else ext
            if ext not in EXTENSOES_FOTO:
                raise ValueError("Formato não suportado. Envie uma imagem JPG, PNG, WEBP ou HEIC.")
            remover_foto_perfil(usuario_atual)
            with open(obter_arquivo_usuario(usuario_atual, f"foto_perfil.{ext}"), "wb") as f:
                f.write(raw)
            st.session_state["ultima_foto_hash"] = hf
            st.session_state.update({"foto_versao": st.session_state.get("foto_versao", 0) + 1, "msg_sucesso": "Foto atualizada!"})
        else:
            limpar_estado_editor_foto()
            st.session_state["ultima_foto_hash"] = hf
            st.session_state.update({"foto_rascunho": base_bytes, "editando_foto": True, "foto_versao": st.session_state.get("foto_versao", 0) + 1})
    except ValueError as err_foto:
        st.session_state.update({"foto_versao": st.session_state.get("foto_versao", 0) + 1, "msg_foto_erro": str(err_foto)})
    st.rerun()


def _ao_alternar_item_lista(dono_lista, item_id, chk_key):
    novo_val = bool(st.session_state.get(chk_key, False))
    definir_item_reaberto_checklist(dono_lista, item_id, reaberto=not novo_val)
    atualizar_item_pre_lista(dono_lista, item_id, Comprado=novo_val)


def _montar_texto_whatsapp_lista(df_pre, localizados_mes, ids_reabertos, cod_fam=""):
    pendentes, comprados = [], []
    if df_pre is not None and not df_pre.empty:
        for row in df_pre.to_dict("records"):
            iid = str(row.get("ID") or "")
            nome_i = str(row.get("Produto") or "").strip()
            if not nome_i:
                continue
            qtd_i = max(1, int(row.get("Quantidade") or 1))
            cat_i = str(row.get("Categoria") or "Outros")
            pego_manual = bool(row.get("Comprado")) and iid not in ids_reabertos
            esta_ok = pego_manual or (iid in localizados_mes)
            if esta_ok:
                comprados.append(f"✅ {nome_i} (x{qtd_i})")
            else:
                pendentes.append(f"• {nome_i} (x{qtd_i}) — {cat_i}")

    partes = ["🛒 *Lista de Compras — Listaí*"]
    if pendentes:
        partes.append("\n*Falta comprar:*\n" + "\n".join(pendentes[:35]))
        if len(pendentes) > 35:
            partes.append(f"... e mais {len(pendentes) - 35} item(ns)")
    if comprados:
        partes.append(f"\n*Já OK ({len(comprados)}):*\n" + "\n".join(comprados[:15]))
        if len(comprados) > 15:
            partes.append(f"... e mais {len(comprados) - 15} item(ns)")
    if not pendentes and not comprados:
        partes.append("\n_(Lista ainda vazia)_")

    if cod_fam:
        partes.append(
            f"\n👨‍👩‍👧‍👦 *Código de conexão da Família:* *{cod_fam}*\n"
            "Para conectar: abra o Listaí → 📝 Lista → 👨‍👩‍👧‍👦 Lista da Família e digite o código acima."
        )
    return "\n".join(partes)


def _renderizar_botoes_compartilhar_lista(texto_msg, key_suffix, tem_codigo=False, texto_btn=None):
    if not texto_btn:
        texto_btn = "📲 Enviar Lista + Código no WhatsApp" if tem_codigo else "📲 Enviar Lista no WhatsApp"
    wa_url = f"https://api.whatsapp.com/send?text={urllib.parse.quote(texto_msg)}"
    st.markdown(
        f'<a href="{html.escape(wa_url)}" target="_blank" rel="noopener noreferrer" style="display:flex;align-items:center;justify-content:center;gap:0.45rem;width:100%;box-sizing:border-box;text-decoration:none;background:linear-gradient(125deg,#16A34A 0%,#15803D 100%);color:#FFFFFF;border-radius:13px;padding:0.62rem 1rem;font-size:0.90rem;font-weight:800;text-align:center;box-shadow:0 5px 14px rgba(22,163,74,0.24);margin:0.35rem 0;">{html.escape(texto_btn)}</a>',
        unsafe_allow_html=True,
    )
    txt_js = json.dumps(texto_msg)
    btn_id = f"cp_{re.sub(r'[^a-zA-Z0-9_]', '_', key_suffix)}"
    components.html(
        f"""
        <button id="{btn_id}" type="button" style="width:100%;background:#FFFFFF;color:#0F172A;border:1.5px solid #CBD5E1;border-radius:12px;padding:8px 12px;font-family:system-ui,-apple-system,sans-serif;font-size:13px;font-weight:700;cursor:pointer;">
          📋 Copiar texto para colar no WhatsApp
        </button>
        <script>
        const b = document.getElementById("{btn_id}");
        const t = {txt_js};
        b.onclick = async () => {{
          try {{
            if (navigator.clipboard && navigator.clipboard.writeText) {{
              await navigator.clipboard.writeText(t);
            }} else {{
              throw new Error("no clipboard");
            }}
          }} catch (_) {{
            const ta = document.createElement("textarea");
            ta.value = t;
            document.body.appendChild(ta);
            ta.select();
            document.execCommand("copy");
            document.body.removeChild(ta);
          }}
          b.textContent = "✅ Copiado! Agora é só colar no WhatsApp";
          b.style.borderColor = "#16A34A";
          b.style.color = "#15803D";
          setTimeout(() => {{
            b.textContent = "📋 Copiar texto para colar no WhatsApp";
            b.style.borderColor = "#CBD5E1";
            b.style.color = "#0F172A";
          }}, 2500);
        }};
        </script>
        """,
        height=44,
        scrolling=False,
    )


@_st_fragment
def renderizar_bloco_lista_interativa(usuario_atual, api_key, gps_regiao):
    df_c, df_v = obter_compras_com_datas(usuario_atual)
    mes_hoje = date.today().strftime("%Y-%m")
    cod_fam = obter_grupo_lista_atual(usuario_atual)
    dono_lista = obter_dono_lista(usuario_atual)
    versao = st.session_state["form_versao"]

    if cod_fam:
        with st.container(key="fam_bar"):
            c_fb, c_fs = st.columns([4, 1], vertical_alignment="center")
            c_fb.markdown(f'<div class="listai-fam-badge">👨‍👩‍👧‍👦 Lista da Família • Código: <span class="listai-fam-code">{html.escape(cod_fam)}</span></div>', unsafe_allow_html=True)
            if c_fs.button("🔄 Atualizar", key="btn_sync_fam", use_container_width=True, help="Buscar novidades da família"):
                st.session_state.pop("_ss_pre_lista_df", None)
                st.session_state.pop("_ss_pre_lista_owner", None)
                rerun_fragmento()

    with st.container(border=True):
        with st.container(key="add_lista_row"):
            c_in, c_bt = st.columns([5, 1], vertical_alignment="bottom")
            novo_item = c_in.text_input("Anotar na lista", placeholder="Ex: Arroz, Café, Leite...", key=f"in_lista_{st.session_state.get('lista_versao', 0)}", label_visibility="collapsed")
            if c_bt.button("➕", key="btn_add_lista", type="primary", use_container_width=True, help="Adicionar na lista"):
                txt_novo = (novo_item or "").strip()
                if not txt_novo:
                    st.warning("Digite um item.")
                else:
                    adicionar_itens_pre_lista(txt_novo, 1, api_key, dono_lista)
                    st.session_state["lista_versao"] = st.session_state.get("lista_versao", 0) + 1
                    rerun_fragmento()

        if not df_c.empty:
            with st.expander("⚡ Adicionar rápido dos itens mais comprados"):
                esc = st.multiselect("Escolha os itens:", df_c["Produto"].value_counts().head(8).index.tolist(), key="ms_mais_comprados")
                if st.button("Adicionar selecionados na lista", disabled=not esc, use_container_width=True):
                    adicionar_itens_pre_lista(", ".join(esc), 1, api_key, dono_lista)
                    rerun_fragmento()

        df_pre = carregar_pre_lista(dono_lista)
        if not df_pre.empty:
            ids_reabertos = obter_ids_reabertos_checklist(dono_lista)
            localizados_mes = localizar_itens_lista_na_compra_mes(df_pre, df_v, mes_hoje, ids_reabertos=ids_reabertos)
            tot_l = len(df_pre)
            pegos = sum(
                1 for r in df_pre.to_dict("records")
                if (bool(r["Comprado"]) and str(r["ID"]) not in ids_reabertos) or str(r["ID"]) in localizados_mes
            )
            st.progress(pegos / tot_l, text=f"✅ {pegos} de {tot_l} ok no mês ({int((pegos / tot_l) * 100)}%)")
            if localizados_mes:
                st.caption("💡 Itens comprados no mês recebem **✅ OK automático** — toque para desmarcar se quiser comprar de novo.")

            mask_ok_series = (df_pre["Comprado"].fillna(False).astype(bool) & (~df_pre["ID"].astype(str).isin(ids_reabertos))) | df_pre["ID"].astype(str).isin(localizados_mes.keys())
            df_pre_exib = df_pre.assign(_ok=mask_ok_series).sort_values(by="_ok", ascending=True)
            with st.container(key="lista_chk_box"):
                for _, row in df_pre_exib.iterrows():
                    iid = str(row["ID"])
                    nome_i, qtd_i, cat_i = row["Produto"], int(row["Quantidade"]), row["Categoria"] or "Outros"
                    pego_manual = bool(row["Comprado"]) and iid not in ids_reabertos
                    loc = localizados_mes.get(iid)
                    esta_ok = pego_manual or bool(loc)
                    ico_i = ICONES_CATEGORIA.get(cat_i, "📦")
                    c_chk, c_lnc, c_del = st.columns([6, 1, 1])

                    if loc:
                        lbl = f"~~{ico_i} {nome_i} (x{qtd_i})~~ · ✅ *OK na compra do mês ({loc['produto']} • {loc['data']} • {formatar_reais(loc['preco'])})*"
                    elif pego_manual:
                        lbl = f"~~{ico_i} {nome_i} (x{qtd_i})~~"
                    else:
                        lbl = f"**{ico_i} {nome_i}** (x{qtd_i}) · *{cat_i}*"

                    c_chk.checkbox(
                        lbl,
                        value=esta_ok,
                        key=f"chk_pre_{iid}",
                        on_change=_ao_alternar_item_lista,
                        args=(dono_lista, iid, f"chk_pre_{iid}"),
                    )

                    if c_lnc.button("💰", key=f"btn_lancar_{iid}", help="Lançar preço em Compra", use_container_width=True):
                        definir_item_reaberto_checklist(dono_lista, iid, reaberto=False)
                        atualizar_item_pre_lista(dono_lista, iid, Comprado=True)
                        st.session_state.pop(f"chk_pre_{iid}", None)
                        st.session_state.pop("aviso_voz", None)
                        st.session_state.pop("aviso_barcode", None)
                        st.session_state.update({
                            "compra_ativa": True, "valor_produto": nome_i, "valor_quantidade": qtd_i,
                            "valor_categoria": cat_i if cat_i in LISTA_CATEGORIAS else "✨ Automática",
                            "form_versao": versao + 1, "pagina_atual": PAGINAS[0], "rolar_topo": True,
                        })
                        st.rerun()
                    if c_del.button("🗑️", key=f"btn_del_pre_{iid}", help="Remover", use_container_width=True):
                        definir_item_reaberto_checklist(dono_lista, iid, reaberto=False)
                        st.session_state.pop(f"chk_pre_{iid}", None)
                        remover_pre_lista(dono_lista, item_id=iid)
                        rerun_fragmento()

            df_pre = carregar_pre_lista(dono_lista)
            if not df_pre.empty:
                ids_reabertos = obter_ids_reabertos_checklist(dono_lista)
                localizados_mes = localizar_itens_lista_na_compra_mes(df_pre, df_v, mes_hoje, ids_reabertos=ids_reabertos)
                with st.expander("✏️ Ajustar item ou categoria da lista"):
                    ops_l = {idx: f"{r['Produto']} (x{int(r['Quantidade'])}) — {r['Categoria'] or 'Outros'}" for idx, r in df_pre.iterrows()}
                    idx_l = st.selectbox("Item da lista", list(ops_l.keys()), format_func=lambda i: ops_l[i], key="sel_aj_lista")
                    if idx_l is not None:
                        row_l = df_pre.loc[idx_l]
                        cat_l = row_l["Categoria"] if row_l["Categoria"] in LISTA_CATEGORIAS else "Outros"
                        with st.form("form_aj_lista", border=False):
                            aj_nome = st.text_input("Produto", value=str(row_l["Produto"]))
                            with st.container(key="edit_qp_lista"):
                                cq_l, cc_l = st.columns(2)
                                aj_qtd = cq_l.number_input("Qtd", min_value=1, value=max(1, int(row_l["Quantidade"])), step=1)
                                aj_cat = cc_l.selectbox("Categoria", LISTA_CATEGORIAS, index=LISTA_CATEGORIAS.index(cat_l))
                            aj_txt = (aj_nome or "").strip()
                            if st.form_submit_button("💾 Atualizar item da lista", use_container_width=True) and aj_txt:
                                atualizar_item_pre_lista(dono_lista, row_l["ID"], Produto=aj_txt, Quantidade=int(aj_qtd or 1), Categoria=aj_cat)
                                rerun_fragmento()

                ids_auto_ok = list(localizados_mes.keys())
                pegos_atual = sum(
                    1 for r in df_pre.to_dict("records")
                    if (bool(r["Comprado"]) and str(r["ID"]) not in ids_reabertos) or str(r["ID"]) in localizados_mes
                )
                with st.container(key="kpi_3cols_lista"):
                    a1, a2, a3 = st.columns(3)
                    if a1.button("🔄 Retornar todos", disabled=(pegos_atual == 0), use_container_width=True, help="Desmarcar todos para uma nova compra"):
                        retornar_checklist_para_pendente(dono_lista)
                        for k_chk in [k for k in list(st.session_state.keys()) if k.startswith("chk_pre_")]:
                            st.session_state.pop(k_chk, None)
                        rerun_fragmento()
                    if a2.button("🧹 Limpar OK", disabled=(pegos_atual == 0), use_container_width=True):
                        remover_pre_lista(dono_lista, apenas_marcados=True, ids_extras=ids_auto_ok)
                        rerun_fragmento()
                    if a3.button("🗑️ Limpar lista", use_container_width=True):
                        remover_pre_lista(dono_lista, tudo=True)
                        rerun_fragmento()

                _renderizar_botoes_compartilhar_lista(
                    _montar_texto_whatsapp_lista(df_pre, localizados_mes, ids_reabertos, cod_fam or ""),
                    "lista_main",
                    tem_codigo=bool(cod_fam),
                )

                mask_pend = (~(df_pre["Comprado"].fillna(False).astype(bool) & (~df_pre["ID"].astype(str).isin(ids_reabertos)))) & (~df_pre["ID"].astype(str).isin(localizados_mes.keys()))
                df_pend = df_pre[mask_pend]
                if not df_pend.empty:
                    df_com = carregar_comunidade_ordenada()
                    res_comp, escopo = comparar_lista_nos_mercados(df_pend, df_com, gps_regiao)
                    if res_comp:
                        st.divider()
                        vencedor = res_comp[0]
                        comparaveis = [r for r in res_comp if r["qtd_enc"] == vencedor["qtd_enc"]]
                        econ = max(0.0, max((r["total"] for r in comparaveis), default=vencedor["total"]) - vencedor["total"])
                        eco_badge = f'<span class="listai-eco-pill">Economia de até {formatar_reais(econ)}</span>' if econ > 0.01 else ""

                        st.markdown(f"**🧠 Onde sua lista sai mais barata hoje** *({html.escape(escopo)})*")
                        st.markdown(
                            f'<div class="listai-winner-card"><div><h3>🏆 {html.escape(vencedor["mercado"])}</h3>'
                            f'<div>📦 <strong>{vencedor["qtd_enc"]} de {vencedor["qtd_total"]}</strong> itens encontrados · {html.escape(vencedor["regiao"])}</div>'
                            f'{eco_badge}</div><div class="listai-winner-price">{formatar_reais(vencedor["total"])}</div></div>',
                            unsafe_allow_html=True,
                        )

                        if cesta_div := calcular_cesta_dividida(df_pend, df_com, gps_regiao, res_comp=res_comp):
                            st.markdown(
                                f'<div class="listai-split-card">'
                                f'<div class="listai-split-title">💡 Dica v2.0: Dividindo em 2 mercados você economiza +{formatar_reais(cesta_div["economia"])}!</div>'
                                f'<div class="listai-split-sub">'
                                f'• <strong>{html.escape(cesta_div["mercado_1"])}</strong>: {len(cesta_div["itens_1"])} {"item" if len(cesta_div["itens_1"]) == 1 else "itens"} ({formatar_reais(cesta_div["sub_1"])})<br>'
                                f'• <strong>{html.escape(cesta_div["mercado_2"])}</strong>: {len(cesta_div["itens_2"])} {"item" if len(cesta_div["itens_2"]) == 1 else "itens"} ({formatar_reais(cesta_div["sub_2"])})<br>'
                                f'Total dividido: <strong>{formatar_reais(cesta_div["total_dividido"])}</strong> (em vez de {formatar_reais(cesta_div["total_unico"])})</div></div>',
                                unsafe_allow_html=True,
                            )
                            with st.expander("📋 Ver o que comprar em cada mercado"):
                                st.markdown(f"**🏪 {html.escape(cesta_div['mercado_1'])} ({formatar_reais(cesta_div['sub_1'])})**")
                                st.caption(" · ".join(f"{x['item']} ({formatar_reais(x['preco'])})" for x in cesta_div["itens_1"]))
                                st.markdown(f"**🏪 {html.escape(cesta_div['mercado_2'])} ({formatar_reais(cesta_div['sub_2'])})**")
                                st.caption(" · ".join(f"{x['item']} ({formatar_reais(x['preco'])})" for x in cesta_div["itens_2"]))

                        if st.button(f"🛒 Comprar em {vencedor['mercado']}", type="primary", use_container_width=True, key="btn_comprar_vencedor_lista"):
                            _abrir_ou_retomar_compra(usuario_atual, vencedor["mercado"], vencedor["regiao"], df_c=df_c)

                        with st.expander(f"🔎 Comparar todos os mercados ({len(res_comp)})"):
                            for idx_c, r in enumerate(res_comp[:6]):
                                sel_ico = "🥇" if idx_c == 0 else ("🥈" if idx_c == 1 else ("🥉" if idx_c == 2 else "🏪"))
                                st.markdown(f"**{sel_ico} {html.escape(r['mercado'])}** — **{formatar_reais(r['total'])}** ({r['qtd_enc']}/{r['qtd_total']} itens)")
                                st.caption("✓ " + " · ".join(f"{it['item']} ({formatar_reais(it['preco'])})" for it in r["itens"]))
                                if r["faltando"]:
                                    st.caption(f"⚠️ Sem preço: {', '.join(r['faltando'])}")
        else:
            st.caption("Sua lista está vazia. Anote acima o que precisa comprar!")

        with st.expander("👨‍👩‍👧‍👦 Lista da Família (Compartilhada)", expanded=False):
            if cod_fam:
                st.success(f"Você está conectado à Lista da Família **`{cod_fam}`**.")
                df_pre_fam = carregar_pre_lista(dono_lista)
                ids_reab_fam = obter_ids_reabertos_checklist(dono_lista)
                loc_mes_fam = localizar_itens_lista_na_compra_mes(df_pre_fam, df_v, mes_hoje, ids_reabertos=ids_reab_fam)
                _renderizar_botoes_compartilhar_lista(
                    _montar_texto_whatsapp_lista(df_pre_fam, loc_mes_fam, ids_reab_fam, cod_fam),
                    "lista_fam",
                    tem_codigo=True,
                )
                if st.button("🚪 Voltar para minha lista pessoal", use_container_width=True, key="btn_sair_fam"):
                    try:
                        definir_grupo_lista(usuario_atual, "")
                        st.session_state["msg_sucesso"] = "Você voltou para sua lista pessoal."
                        st.rerun()
                    except Exception as e_fam:
                        st.warning(str(e_fam))
            else:
                st.caption("Divida a mesma lista em tempo real com outra pessoa da sua casa.")
                copiar_at = st.checkbox("Copiar meus itens pendentes para a nova lista da família", value=True, key="chk_copiar_fam")
                if st.button("🏠 Criar lista da família", type="primary", use_container_width=True, key="btn_criar_fam"):
                    novo_cod = gerar_codigo_familia()
                    try:
                        if copiar_at:
                            copiar_itens_para_familia(usuario_atual, f"fam:{novo_cod}")
                        definir_grupo_lista(usuario_atual, novo_cod)
                        st.session_state["msg_sucesso"] = f"Lista da Família criada! Código: **`{novo_cod}`**."
                        st.rerun()
                    except Exception as e_fam:
                        st.warning(str(e_fam))

                st.divider()
                with st.form("form_entrar_fam", border=False):
                    cod_in = st.text_input("Já tem um código?", placeholder="Ex: CASA-7K9P2M")
                    if st.form_submit_button("🔗 Entrar na lista da família", use_container_width=True):
                        if not (cod_ok := validar_codigo_familia(cod_in or "")):
                            st.warning("Código inválido. Use o formato `CASA-XXXXXX`.")
                        else:
                            try:
                                definir_grupo_lista(usuario_atual, cod_ok)
                                st.session_state["msg_sucesso"] = f"Conectado à lista da família **`{cod_ok}`**!"
                                st.rerun()
                            except Exception as e_fam:
                                st.warning(str(e_fam))


def renderizar_graficos_compras(df, df_validos, limite_mensal=0.0):
    if df_validos.empty:
        st.info("Adicione compras com data para visualizar os gráficos.")
        return
    import altair as alt

    visao = st.radio("Agrupar evolução mensal por:", ["Total do Mês", "Por Categoria", "Por Supermercado"], horizontal=True)
    paleta = ["#D91E2A", "#0B4EA2", "#E11D48", "#1D4ED8", "#991B1B", "#3B82F6", "#FB7185", "#60A5FA"]
    col_g, col_c = st.columns([3, 2])

    with col_g:
        df_v = df_validos.copy()
        meses_ord = sorted(df_v["Mês"].unique())
        mapa_lbl = {m: f"{m[5:]}/{m[:4]}" for m in meses_ord}
        ord_lbls, df_v["Mês_Label"] = [mapa_lbl[m] for m in meses_ord], df_v["Mês"].map(mapa_lbl)

        if visao in ("Por Categoria", "Por Supermercado"):
            col_cor = "Categoria" if visao == "Por Categoria" else "Mercado"
            if col_cor == "Mercado":
                df_v["Mercado"] = df_v["Supermercado"].replace("", "Não informado").fillna("Não informado")
            g = df_v.groupby(["Mês", "Mês_Label", col_cor], as_index=False)["Total"].sum()
            g["Valor_fmt"] = g["Total"].apply(formatar_reais)
            chart_m = alt.Chart(g).mark_bar(cornerRadiusTopLeft=5, cornerRadiusTopRight=5).encode(
                x=alt.X("Mês_Label:N", sort=ord_lbls, title=None, axis=alt.Axis(labelAngle=0, labelColor="#132A1E")),
                y=alt.Y("Total:Q", title="Gasto (R$)", axis=alt.Axis(labelColor="#132A1E", titleColor="#064E3B")),
                color=alt.Color(f"{col_cor}:N", scale=alt.Scale(range=paleta), legend=alt.Legend(orient="bottom", columns=2, title=None, labelColor="#132A1E")),
                tooltip=[alt.Tooltip("Mês_Label:N", title="Mês"), alt.Tooltip(f"{col_cor}:N", title=col_cor), alt.Tooltip("Valor_fmt:N", title="Total")],
            ).properties(height=270, title=f"Gastos Mensais ({visao})")
        else:
            g = df_v.groupby(["Mês", "Mês_Label"], as_index=False)["Total"].sum()
            g["Valor_fmt"] = g["Total"].apply(formatar_reais)
            teto_y = max(g["Total"].max() * 1.18, limite_mensal * 1.12 if limite_mensal > 0 else 0.0, 10.0)
            barras = alt.Chart(g).mark_bar(cornerRadiusTopLeft=7, cornerRadiusTopRight=7, color="#16A34A", size=34).encode(
                x=alt.X("Mês_Label:N", sort=ord_lbls, title=None, axis=alt.Axis(labelAngle=0, labelColor="#132A1E")),
                y=alt.Y("Total:Q", title="Gasto (R$)", scale=alt.Scale(domain=[0, teto_y]), axis=alt.Axis(labelColor="#132A1E", titleColor="#064E3B")),
                tooltip=[alt.Tooltip("Mês_Label:N", title="Mês"), alt.Tooltip("Valor_fmt:N", title="Total Gasto")],
            )
            camadas, tit = [barras, barras.mark_text(align="center", baseline="bottom", dy=-5, fontWeight="bold", color="#064E3B").encode(text="Valor_fmt:N")], []
            if len(g) >= 2:
                media = g["Total"].mean()
                camadas.append(alt.Chart(pd.DataFrame({"Media": [media]})).mark_rule(strokeDash=[5, 4], color="#064E3B", size=2).encode(y="Media:Q"))
                tit.append(f"média: {formatar_reais(media)}")
            if limite_mensal > 0:
                camadas.append(alt.Chart(pd.DataFrame({"Limite": [limite_mensal]})).mark_rule(strokeDash=[3, 3], color="#DC2626", size=2).encode(y="Limite:Q"))
                tit.append(f"limite: {formatar_reais(limite_mensal)}")
            chart_m = alt.layer(*camadas).properties(height=270, title=f"Evolução Mensal ({' • '.join(tit)})" if tit else "Evolução Mensal")
        st.altair_chart(chart_m.configure(background="#FFFFFF"), use_container_width=True)

    with col_c:
        rc = df.groupby("Categoria", as_index=False)["Total"].sum().sort_values("Total", ascending=False)
        rc["Label"] = rc.apply(lambda r: f"{formatar_reais(r['Total'])} ({(r['Total'] / max(rc['Total'].sum(), 0.01)) * 100:.0f}%)", axis=1)
        bc = alt.Chart(rc).mark_bar(cornerRadiusTopRight=6, cornerRadiusBottomRight=6).encode(
            y=alt.Y("Categoria:N", sort="-x", title=None, axis=alt.Axis(labelColor="#132A1E")),
            x=alt.X("Total:Q", title=None, axis=None, scale=alt.Scale(domain=[0, max(rc["Total"].max() * 1.55, 10)])),
            color=alt.Color("Total:Q", scale=alt.Scale(range=["#4ADE80", "#16A34A", "#064E3B"]), legend=None),
            tooltip=[alt.Tooltip("Categoria:N", title="Categoria"), alt.Tooltip("Label:N", title="Gasto")],
        )
        st.altair_chart((bc + bc.mark_text(align="left", baseline="middle", dx=6, fontSize=11, fontWeight="bold", color="#064E3B").encode(text="Label:N")).properties(height=270, title="Onde você gastou mais").configure(background="#FFFFFF"), use_container_width=True)


def renderizar_grupos_historico(df_exib, col_grupo, total_geral, modo="categoria", usuario_atual=None, df_completo=None):
    resumo = df_exib.groupby(col_grupo, as_index=False)["Total"].sum().sort_values("Total", ascending=False)
    total_base, abrir_todos = max(total_geral, 0.01), len(resumo) <= 4
    for idx, row_g in enumerate(resumo.itertuples(index=False)):
        nome_grp, total_grp = getattr(row_g, col_grupo), float(row_g.Total)
        pct = min(100.0, (total_grp / total_base) * 100)
        sub = df_exib[df_exib[col_grupo] == nome_grp].sort_values(by=("Data_dt" if modo == "categoria" else ["Categoria", "Data_dt"]), ascending=(False if modo == "categoria" else [True, False]), na_position="last")
        ico = ICONES_CATEGORIA.get(nome_grp, "📦") if modo == "categoria" else "🏪"
        qtd = len(sub)
        plural = "item" if qtd == 1 else "itens"
        st.markdown(
            f'<div class="listai-hist-card"><div class="listai-hist-head">'
            f'<div class="listai-hist-title">{ico} {html.escape(str(nome_grp))} <span class="listai-hist-badge">{qtd} {plural} • {pct:.0f}%</span></div>'
            f'<div class="listai-hist-total">{formatar_reais(total_grp)}</div></div>'
            f'<div class="listai-hist-track"><div class="listai-hist-fill" style="width:{pct:.1f}%"></div></div></div>',
            unsafe_allow_html=True,
        )
        with st.expander(f"Ver produtos de {nome_grp} ({qtd})", expanded=(abrir_todos or idx == 0)):
            itens = []
            for r in sub.to_dict("records"):
                dt_txt, merc_str, cat_str = fmt_dt(r.get("Data_dt")), html.escape(str(r.get("Supermercado") or "Não informado")), str(r.get("Categoria") or "Outros")
                meta = f"🏪 {merc_str} · 📅 {dt_txt}" if modo == "categoria" else f"{ICONES_CATEGORIA.get(cat_str, '📦')} {html.escape(cat_str)} · 📅 {dt_txt}"
                itens.append(f'<div class="listai-hist-item"><div><div class="listai-hist-prod">{html.escape(str(r.get("Produto", "")))} <small>(x{fmt_qtd(r.get("Quantidade", 1))})</small></div><div class="listai-hist-meta">{meta}</div></div><div class="listai-hist-right"><div class="listai-hist-val">{formatar_reais(float(r.get("Total", 0.0)))}</div><div class="listai-hist-unit">{formatar_reais(float(r.get("Preço Unitário", 0.0)))}/un</div></div></div>')
            st.markdown("".join(itens), unsafe_allow_html=True)
            if modo == "supermercado" and usuario_atual and nome_grp and nome_grp != "Não informado":
                reg_m = str(sub.iloc[0].get("Região") or "")
                if st.button(f"🛒 Retomar compra em {nome_grp}", key=f"btn_retomar_hist_{idx}", use_container_width=True):
                    _abrir_ou_retomar_compra(usuario_atual, str(nome_grp), reg_m, df_c=df_completo)


def _montar_row_feed(r, mostrar_data=False):
    cat = str(r.get("Categoria") or "Outros")
    tags = f'<span class="listai-feed-tag">🏪 {html.escape(str(r.get("Supermercado") or "Não informado"))}</span><span class="listai-feed-tag listai-feed-tag-cat">{html.escape(cat)}</span>'
    if mostrar_data:
        tags += f'<span class="listai-feed-tag">📅 {fmt_dt(r.get("Data_dt"))}</span>'
    return f'<div class="listai-feed-row"><div class="listai-feed-left"><div class="listai-feed-ico">{ICONES_CATEGORIA.get(cat, "📦")}</div><div class="listai-feed-info"><div class="listai-feed-name">{html.escape(str(r.get("Produto", "")))} <small>(x{fmt_qtd(r.get("Quantidade", 1))})</small></div><div class="listai-feed-tags">{tags}</div></div></div><div class="listai-hist-right"><div class="listai-hist-val">{formatar_reais(float(r.get("Total", 0.0)))}</div><div class="listai-hist-unit">{formatar_reais(float(r.get("Preço Unitário", 0.0)))}/un</div></div></div>'


def renderizar_lista_geral_historico(df_tab, agrupar_por_data=True):
    regs = df_tab.head(100).to_dict("records")
    if not agrupar_por_data:
        st.markdown(f'<div class="listai-feed-box">{"".join(_montar_row_feed(r, True) for r in regs)}</div>', unsafe_allow_html=True)
        return
    blocos, mapa, hoje = [], {}, date.today().strftime("%d/%m/%Y")
    for r in regs:
        dia = fmt_dt(r.get("Data_dt"))
        if dia not in mapa:
            mapa[dia] = {"dia": dia, "total": 0.0, "itens": []}
            blocos.append(mapa[dia])
        mapa[dia]["total"] += float(r.get("Total", 0.0))
        mapa[dia]["itens"].append(r)
    partes = []
    for g in blocos:
        dia_lbl = f"Hoje ({g['dia']})" if g["dia"] == hoje else g["dia"]
        rows_html = "".join(_montar_row_feed(r) for r in g["itens"])
        partes.append(f'<div class="listai-feed-day"><span>📅 {html.escape(dia_lbl)}</span><span>Total: {formatar_reais(g["total"])}</span></div><div class="listai-feed-box">{rows_html}</div>')
    st.markdown("".join(partes), unsafe_allow_html=True)


# --- Páginas ---
def pagina_compra(ctx):
    usuario_atual, nome_usuario, api_key = ctx["usuario"], ctx["nome"], ctx["api_key"]
    gps_regiao, gps_mercados = ctx["gps_regiao"], ctx["gps_mercados"]

    mes_hoje = date.today().strftime("%Y-%m")
    df_c, df_v = obter_compras_com_datas(usuario_atual)
    gasto_mes = 0.0 if df_v.empty else float(df_v.loc[df_v["Mês"] == mes_hoje, "Total"].sum())
    dono_lista = obter_dono_lista(usuario_atual)
    df_pre = carregar_pre_lista(dono_lista)
    ids_reabertos = obter_ids_reabertos_checklist(dono_lista)
    localizados_mes = localizar_itens_lista_na_compra_mes(df_pre, df_v, mes_hoje, ids_reabertos=ids_reabertos)
    pend = sum(
        1 for r in df_pre.to_dict("records")
        if not (bool(r.get("Comprado")) and str(r.get("ID")) not in ids_reabertos) and str(r.get("ID")) not in localizados_mes
    ) if not df_pre.empty else 0

    with st.container(key="kpi_2cols_compra"):
        k1, k2 = st.columns(2)
        k1.metric("📅 Gasto no mês", formatar_reais(gasto_mes))
        k2.metric("📝 Na lista", f"{pend} pendente(s)" if pend else "Tudo ok ✅")

    renderizar_painel_limite_mensal(usuario_atual, "compra", gasto_mes=gasto_mes)

    mercados_reg = carregar_mercados()
    regioes = ([gps_regiao] if gps_regiao and gps_regiao not in mercados_reg else []) + sorted(mercados_reg.keys())
    op_reg = regioes + ["➕ Nova região..."]

    if (rp := st.session_state.pop("regiao_para_selecionar", None)) in op_reg:
        st.session_state["sel_reg_compra"] = rp
    if st.session_state.get("sel_reg_compra") not in op_reg:
        st.session_state["sel_reg_compra"] = gps_regiao if gps_regiao in op_reg else op_reg[0]

    reg_sel = st.session_state["sel_reg_compra"]
    reg_ativa = str(st.session_state.get("input_nova_regiao") or "").strip() if reg_sel == "➕ Nova região..." else str(reg_sel or "")
    versao, dist_gps = st.session_state["form_versao"], dict(gps_mercados)

    lista_m = [st.session_state["valor_supermercado"].strip()] if str(st.session_state.get("valor_supermercado") or "").strip() else []
    for m in ([n for n, _ in gps_mercados] if reg_ativa == gps_regiao else []) + list(mercados_reg.get(reg_ativa, [])):
        if m not in lista_m:
            lista_m.append(m)
    op_merc = lista_m + ["➕ Novo supermercado..."]

    if (mp := st.session_state.pop("merc_para_selecionar", None)) in op_merc:
        st.session_state["sel_merc_compra"] = mp
    if st.session_state.get("sel_merc_compra") not in op_merc:
        st.session_state["sel_merc_compra"] = op_merc[0]

    if not st.session_state.get("compra_ativa", False):
        if resumo_hoje := obter_resumo_ultima_compra_hoje(df_c):
            if st.button(
                f"🔄 Retomar compra de hoje em {resumo_hoje['mercado']} ({resumo_hoje['qtd']} itens • {formatar_reais(resumo_hoje['total'])})",
                use_container_width=True,
                key="btn_retomar_compra_hoje",
            ):
                _abrir_ou_retomar_compra(usuario_atual, resumo_hoje["mercado"], resumo_hoje["regiao"] or reg_ativa, df_c=df_c)

        with st.container(border=True):
            st.markdown(
                '<div class="listai-start-hero"><h3>🛒 Pronto para ir às compras?</h3>'
                '<p>Escolha o supermercado e toque em <strong>Iniciar Compra</strong>. Ele ficará travado até você finalizar.</p></div>',
                unsafe_allow_html=True,
            )
            merc_ini = st.selectbox(
                "🏪 Onde você vai comprar?", op_merc, key="sel_merc_compra",
                format_func=(lambda m: f"{m} ({formatar_distancia(dist_gps[m])})" if reg_ativa == gps_regiao and dist_gps.get(m) is not None else m),
            )
            merc_ini_final = (st.text_input("Nome do Supermercado", placeholder="Ex: Atacadão, Mercado Central", key="in_merc_inicio") or "").strip() if merc_ini == "➕ Novo supermercado..." else str(merc_ini or "")

            with st.expander(f"📍 Região: {reg_ativa or 'Selecionar'}", expanded=(reg_sel == "➕ Nova região...")):
                reg_esc = st.selectbox("📍 Região", op_reg, key="sel_reg_compra")
                if reg_esc == "➕ Nova região...":
                    st.text_input("Nome da nova região", placeholder="Ex: Campinas - Centro", key="input_nova_regiao")

            if pend > 0:
                st.caption(f"📝 Você tem **{pend}** {'item pendente' if pend == 1 else 'itens pendentes'} na sua **Lista**.")

            if st.button("🛒 Iniciar Compra", type="primary", use_container_width=True, key="btn_iniciar_compra"):
                if merc_ini == "➕ Novo supermercado..." and not merc_ini_final:
                    st.warning("Informe o nome do supermercado.")
                elif not reg_ativa:
                    st.warning("Informe a região da compra.")
                else:
                    _abrir_ou_retomar_compra(usuario_atual, merc_ini_final, reg_ativa, df_c=df_c)
        renderizar_tutorial_app()
        return

    # Compra Ativa: supermercado e região travados até finalizar a compra
    merc_travado = str(st.session_state.get("compra_ativa_merc") or "").strip()
    if not merc_travado:
        cand = str(st.session_state.get("sel_merc_compra") or "")
        merc_travado = cand if cand and cand != "➕ Novo supermercado..." else (lista_m[0] if lista_m else "Supermercado")
        st.session_state["compra_ativa_merc"] = merc_travado
    reg_travada = str(st.session_state.get("compra_ativa_regiao") or "").strip() or reg_ativa or "Minha Região"
    st.session_state["compra_ativa_regiao"] = reg_travada
    merc_final, reg_final = merc_travado, reg_travada

    with st.container(border=True):
        st.markdown("#### 🛒 Adicionar Produto")
        st.markdown(
            f'<div class="listai-lock-merc"><div>'
            f'<div class="listai-lock-merc-nome">🏪 {html.escape(merc_final)}</div>'
            f'<div class="listai-lock-merc-sub">📍 {html.escape(reg_final)} · Para trocar de mercado, finalize a compra abaixo</div>'
            f'</div><span class="listai-lock-pill">🔒 TRAVADO</span></div>',
            unsafe_allow_html=True,
        )

        if aviso := st.session_state.get("aviso_voz"):
            st.info(f'🎤 **Ouvi:** *"{aviso["transcricao"]}"* • **{aviso["categoria"]}**')
        if err_v := st.session_state.pop("aviso_voz_erro", None):
            st.warning(err_v)
        if aviso_bc := st.session_state.pop("aviso_barcode", None):
            st.success(f"🏷️ **Código `{aviso_bc['codigo']}` identificado:** {aviso_bc['produto']} — digite o preço abaixo e toque em **✅ Adicionar**!")

        prod = st.text_input("Produto", value=st.session_state["valor_produto"], placeholder="Ex: Arroz 5kg, Sabão Omo, Café...", key=f"input_produto_{versao}")
        with st.container(key="row_qtd_preco"):
            c_qtd, c_prc = st.columns(2)
            qtd = c_qtd.number_input("Qtd", min_value=1, value=int(st.session_state["valor_quantidade"]), step=1, key=f"input_qtd_{versao}")
            with c_prc:
                with st.container(key="preco_limpo"):
                    preco = st.number_input("Preço (R$)", min_value=0.01, value=float(st.session_state["valor_preco"]), step=0.01, format="%.2f", key=f"input_preco_{versao}")

        cat_opcoes = ["✨ Automática"] + LISTA_CATEGORIAS
        cat_def = st.session_state.get("valor_categoria", "✨ Automática")
        cat_esc = st.selectbox("🏷️ Categoria", cat_opcoes, index=cat_opcoes.index(cat_def) if cat_def in cat_opcoes else 0, key=f"input_cat_{versao}", format_func=lambda c: c if c == "✨ Automática" else f"{ICONES_CATEGORIA.get(c, '📦')} {c}")

        clicou_add = st.button("✅ Adicionar", type="primary", use_container_width=True, key=f"btn_add_prod_{versao}")

        audio_res = renderizar_gravador_voz_v2(versao)
        if not api_key:
            st.caption("🎤 Para usar a voz ou o leitor Pix, informe sua Chave Gemini em **👤 Perfil → Inteligência Artificial**.")

        if audio_res is not None:
            ab, audio_mime = audio_res
            ah = hashlib.sha256(ab).hexdigest()
            if ah != st.session_state.get("ultimo_audio_hash"):
                st.session_state["ultimo_audio_hash"] = ah
                if not api_key:
                    st.session_state.update({"aviso_voz_erro": "Configure a Chave Gemini em **👤 Perfil → Inteligência Artificial** para usar a voz.", "form_versao": versao + 1})
                    st.rerun()
                else:
                    with st.spinner("Ouvindo e preenchendo..."):
                        try:
                            dv = reconhecer_produto_por_voz(ab, api_key, mime_type=audio_mime or "audio/webm")
                            if not dv["produto"]:
                                st.session_state.update({"aviso_voz_erro": "Não entendi o produto. Tente falar mais perto do microfone.", "form_versao": versao + 1})
                            else:
                                st.session_state.update({
                                    "valor_produto": dv["produto"], "valor_quantidade": dv["quantidade"],
                                    "valor_preco": dv["preco_unitario"] or 1.00,
                                    "valor_categoria": dv["categoria"] if dv["categoria"] in LISTA_CATEGORIAS else "✨ Automática",
                                    "aviso_voz": dv, "form_versao": versao + 1,
                                })
                            st.rerun()
                        except Exception:
                            st.session_state.update({"aviso_voz_erro": "Não foi possível processar o áudio agora. Tente novamente.", "form_versao": versao + 1})
                            st.rerun()

        with st.expander(f"📅 Data ({date.today().strftime('%d/%m/%Y')}) e compartilhamento", expanded=False):
            cd1, cd2 = st.columns(2, vertical_alignment="center")
            data_c = cd1.date_input("Data da compra", value=date.today(), format="DD/MM/YYYY", key=f"input_dt_{versao}")
            comp = cd2.checkbox("📢 Compartilhar preço", value=True, key=f"input_comp_{versao}")
            st.caption(f"📍 Região desta compra: **{reg_final}**")

        dt_usar = data_c if isinstance(data_c, date) else date.today()

        if res_pix := renderizar_leitor_pix(api_key, merc_final, versao, travar_mercado=True):
            selecionados, merc_usar = res_pix
            v_tot_lote = sum(it["quantidade"] * it["preco_unitario"] for it in selecionados)
            orc = carregar_orcamento_mensal(usuario_atual)
            lim, mes_c = float(orc["limite"]), dt_usar.strftime("%Y-%m")
            novo_tot = gasto_mes + (v_tot_lote if mes_c == mes_hoje else 0.0)
            if lim > 0 and orc["bloquear"] and mes_c == mes_hoje and novo_tot > lim:
                st.error(f"🚫 Bloqueado pelo limite mensal de **{formatar_reais(lim)}**!")
            else:
                registrar_varios_mercados(reg_final, [merc_usar])
                linhas_u = [[dt_usar.isoformat(), reg_final, merc_usar, it["produto"], it["categoria"], it["quantidade"], it["preco_unitario"], it["quantidade"] * it["preco_unitario"]] for it in selecionados]
                novos_ids = salvar_compra_usuario(usuario_atual, pd.DataFrame(linhas_u, columns=COLUNAS))
                st.session_state.setdefault("compra_sessao_ids", []).extend(novos_ids)
                marcados_l = sincronizar_compra_na_lista(dono_lista, [it["produto"] for it in selecionados], dt_usar)
                if comp:
                    linhas_c = [[dt_usar.isoformat(), reg_final, merc_usar, it["produto"], it["categoria"], it["preco_unitario"], nome_usuario] for it in selecionados]
                    salvar_preco_comunidade(pd.DataFrame(linhas_c, columns=COLUNAS_COMUNIDADE))
                if lim > 0 and mes_c == mes_hoje and novo_tot > lim:
                    st.session_state["msg_limite_alerta"] = f"⚠️ Gastos do mês chegaram a **{formatar_reais(novo_tot)}** (acima do limite de **{formatar_reais(lim)}**)."
                st.session_state.pop("itens_foto_lidos", None)
                st.session_state.pop("ultimo_cupom_hash", None)
                extra_l = f" 📝 Lista OK: {', '.join(marcados_l)}." if marcados_l else ""
                st.session_state.update({"msg_sucesso": f"📸 **{len(selecionados)} item(ns)** salvos em **{merc_usar}**!{extra_l}", "form_versao": versao + 1})
                st.rerun()

        if clicou_add:
            prod_ok = (prod or "").strip()
            qtd_ok = int(qtd or 1)
            preco_ok = float(preco or 0.01)
            if not prod_ok:
                st.warning("Digite ou fale o nome do produto.")
            else:
                v_tot, orc = float(qtd_ok) * preco_ok, carregar_orcamento_mensal(usuario_atual)
                lim, mes_c = float(orc["limite"]), dt_usar.strftime("%Y-%m")
                novo_tot = gasto_mes + (v_tot if mes_c == mes_hoje else 0.0)
                if lim > 0 and orc["bloquear"] and mes_c == mes_hoje and novo_tot > lim:
                    st.error(f"🚫 Bloqueado pelo limite mensal de **{formatar_reais(lim)}**!")
                else:
                    av = st.session_state.get("aviso_voz")
                    cat = cat_esc if cat_esc != "✨ Automática" else (av["categoria"] if (av and normalizar_texto(prod_ok) == normalizar_texto(av.get("produto", "")) and av.get("categoria") in LISTA_CATEGORIAS) else identificar_categoria(prod_ok, api_key))
                    registrar_varios_mercados(reg_final, [merc_final])
                    novos_ids = salvar_compra_usuario(usuario_atual, pd.DataFrame([[dt_usar.isoformat(), reg_final, merc_final, prod_ok, cat, qtd_ok, preco_ok, v_tot]], columns=COLUNAS))
                    st.session_state.setdefault("compra_sessao_ids", []).extend(novos_ids)
                    marcados_l = sincronizar_compra_na_lista(dono_lista, [prod_ok], dt_usar)
                    extra = ""
                    if comp:
                        salvar_preco_comunidade(pd.DataFrame([[dt_usar.isoformat(), reg_final, merc_final, prod_ok, cat, preco_ok, nome_usuario]], columns=COLUNAS_COMUNIDADE))
                        extra = " Preço compartilhado!"
                    if marcados_l:
                        extra += f" 📝 Lista OK: **{', '.join(marcados_l)}**."
                    if lim > 0 and mes_c == mes_hoje and novo_tot > lim:
                        st.session_state["msg_limite_alerta"] = f"⚠️ Gastos do mês chegaram a **{formatar_reais(novo_tot)}** (acima do limite de **{formatar_reais(lim)}**)."
                    st.session_state.update({
                        "msg_sucesso": f"'{prod_ok}' adicionado em **{merc_final}** ({cat}).{extra}",
                        "valor_produto": "", "valor_quantidade": 1, "valor_preco": 1.00,
                        "valor_categoria": "✨ Automática", "valor_supermercado": "",
                        "form_versao": versao + 1,
                    })
                    st.session_state.pop("aviso_voz", None)
                    st.session_state.pop("aviso_barcode", None)
                    st.rerun()

    renderizar_itens_compra_ativa(df_c, usuario_atual, merc_final, dt_usar)


def pagina_lista(ctx):
    st.subheader("📝 Lista de Compras")
    renderizar_bloco_lista_interativa(ctx["usuario"], ctx["api_key"], ctx["gps_regiao"])


def pagina_graficos(ctx):
    usuario_atual, gps_regiao = ctx["usuario"], ctx["gps_regiao"]
    st.subheader("📊 Gráficos e Gastos")
    df_c, df_v = obter_compras_com_datas(usuario_atual)
    mes_hoje = date.today().strftime("%Y-%m")
    gasto, media, delta = 0.0, 0.0, None
    if not df_v.empty:
        tot_m = df_v.groupby("Mês")["Total"].sum()
        gasto, media = float(tot_m.get(mes_hoje, 0.0)), float(tot_m.mean())
        if (ant := [m for m in sorted(tot_m.index) if m < mes_hoje]) and gasto > 0:
            delta = f"{formatar_delta_reais(gasto - float(tot_m[ant[-1]]))} vs {ant[-1][5:]}/{ant[-1][:4]}"

    renderizar_painel_limite_mensal(usuario_atual, "graficos", gasto_mes=gasto)
    if not df_c.empty:
        with st.container(key="kpi_4cols_graf"):
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("💰 Total Geral", formatar_reais(df_c["Total"].sum()))
            m2.metric("📅 Mês Atual", formatar_reais(gasto), delta=delta, delta_color="inverse")
            m3.metric("📈 Média Mensal", formatar_reais(media))
            m4.metric("🛍️ Itens", len(df_c))

        with st.container(border=True):
            renderizar_graficos_compras(df_c, df_v, limite_mensal=float(carregar_orcamento_mensal(usuario_atual)["limite"]))
    else:
        with st.container(border=True):
            st.info("Você ainda não tem compras registradas. Adicione em **🛒 Compra**!")

    df_com = carregar_comunidade_ordenada()
    prods_ev = listar_produtos_evolucao(df_c, df_com, gps_regiao)
    if prods_ev:
        with st.expander("📈 Evolução e Inflação por Produto (v2.0)", expanded=False):
            prod_ev = st.selectbox("Escolha um produto para acompanhar o preço:", prods_ev, key="sel_ev_prod")
            df_ev, res_ev = analisar_evolucao_produto(df_c, df_com, prod_ev or "", gps_regiao)
            if res_ev and not df_ev.empty:
                with st.container(key="kpi_3cols_ev"):
                    e1, e2, e3 = st.columns(3)
                    e1.metric("🏆 Menor visto", formatar_reais(res_ev["minimo"]))
                    e2.metric("📊 Preço médio", formatar_reais(res_ev["medio"]))
                    e3.metric("📌 Último preço", formatar_reais(res_ev["ultimo"]))

                var = res_ev["variacao_pct"]
                if res_ev["qtd"] >= 2:
                    if var > 2.0:
                        st.markdown(f'<span class="listai-trend-up">🔺 Subiu {var:.1f}% desde o 1º registro</span> · Mais barato em <strong>{html.escape(res_ev["melhor_mercado"])}</strong>', unsafe_allow_html=True)
                    elif var < -2.0:
                        st.markdown(f'<span class="listai-trend-down">🔻 Caiu {abs(var):.1f}% desde o 1º registro</span> · Mais barato em <strong>{html.escape(res_ev["melhor_mercado"])}</strong>', unsafe_allow_html=True)
                    else:
                        st.caption(f"⚖️ Preço estável · Mais barato em **{res_ev['melhor_mercado']}**")

                import altair as alt
                df_ev["Data_fmt"] = df_ev["Data_dt"].dt.strftime("%d/%m/%Y")
                df_ev["Preco_fmt"] = df_ev["Preço"].apply(formatar_reais)
                ch_ev = (
                    alt.Chart(df_ev)
                    .mark_line(point=True, strokeWidth=2.5, color="#16A34A")
                    .encode(
                        x=alt.X("Data_dt:T", title=None, axis=alt.Axis(format="%d/%m", labelColor="#132A1E")),
                        y=alt.Y("Preço:Q", title="Preço (R$)", scale=alt.Scale(zero=False), axis=alt.Axis(labelColor="#132A1E", titleColor="#064E3B")),
                        tooltip=[
                            alt.Tooltip("Data_fmt:N", title="Data"),
                            alt.Tooltip("Produto:N", title="Produto"),
                            alt.Tooltip("Supermercado:N", title="Mercado"),
                            alt.Tooltip("Preco_fmt:N", title="Preço"),
                        ],
                    )
                    .properties(height=220)
                    .configure(background="#FFFFFF")
                )
                st.altair_chart(ch_ev, use_container_width=True)
            else:
                st.caption("Ainda não há registros suficientes com data para esse produto.")


def pagina_historico(ctx):
    usuario_atual = ctx["usuario"]
    st.subheader("🧾 Histórico de Compras")
    df_c, df_v = obter_compras_com_datas(usuario_atual)
    if df_c.empty:
        with st.container(border=True):
            st.info("Nenhuma compra no histórico ainda. Cadastre itens em **🛒 Compra**!")
        return

    with st.container(border=True):
        df_e = df_c.copy()
        df_e["Supermercado"] = df_e["Supermercado"].replace("", "Não informado").fillna("Não informado")
        df_e["Categoria"] = df_e["Categoria"].replace("", "Outros").fillna("Outros")
        with st.container(key="kpi_4cols_hist"):
            f1, f2, f3, f4 = st.columns(4)
            mes_s = f1.selectbox("📅 Mês", ["Todos"] + (sorted(df_v["Mês"].unique(), reverse=True) if not df_v.empty else []))
            merc_s = f2.selectbox("🏪 Mercado", ["Todos"] + sorted(df_e["Supermercado"].unique()))
            cat_s = f3.selectbox("🏷️ Categoria", ["Todas"] + sorted(df_e["Categoria"].unique()))
            busca = (f4.text_input("🔎 Buscar", placeholder="Ex: arroz...") or "").strip()

        if mes_s != "Todos":
            df_e = df_e[df_e["Data_dt"].dt.strftime("%Y-%m") == mes_s]
        if merc_s != "Todos":
            df_e = df_e[df_e["Supermercado"] == merc_s]
        if cat_s != "Todas":
            df_e = df_e[df_e["Categoria"] == cat_s]
        if busca:
            th = normalizar_texto(busca)
            df_e = df_e[[th in normalizar_texto(p) for p in df_e["Produto"]]]

    if df_e.empty:
        st.warning("Nenhuma compra encontrada com os filtros selecionados.")
    else:
        tot_f = float(df_e["Total"].sum())
        with st.container(key="kpi_2cols_hist"):
            hm1, hm2 = st.columns(2)
            hm1.metric("💰 Total Filtrado", formatar_reais(tot_f))
            hm2.metric("🛍️ Compras", f"{len(df_e)} itens · {df_e['Categoria'].nunique()} cat.")

        with st.expander("✏️ Editar uma compra", expanded=(st.session_state.get("edit_hist_idx") is not None)):
            ops_ed = {i: f"{r['Data'] or 'Sem data'} | {r['Produto']} (x{fmt_qtd(r['Quantidade'])}) — {formatar_reais(float(r['Total']))}" for i, r in df_e.iloc[::-1].iterrows()}
            idx_ed = st.selectbox("Selecione o produto:", list(ops_ed.keys()), format_func=lambda i: ops_ed[i], key="sel_hist_edit")
            if idx_ed is not None:
                renderizar_editor_compra(df_c, idx_ed, "edit_hist_idx", usuario_atual)

        aba_cat, aba_merc, aba_lst = st.tabs(["🏷️ Categoria", "🏪 Mercado", "📋 Geral"])
        with aba_cat:
            renderizar_grupos_historico(df_e, "Categoria", tot_f, modo="categoria")
        with aba_merc:
            renderizar_grupos_historico(df_e, "Supermercado", tot_f, modo="supermercado", usuario_atual=usuario_atual, df_completo=df_c)
        with aba_lst:
            co, ce = st.columns([3, 1.4], vertical_alignment="bottom")
            ordem = co.radio("Ordenar:", ["Mais recentes", "Maior valor", "Produto (A–Z)"], horizontal=True, key="hist_ordem_lista")
            df_t = df_e.sort_values(by="Data_dt", ascending=False, na_position="last") if ordem == "Mais recentes" else (df_e.sort_values(by="Total", ascending=False) if ordem == "Maior valor" else df_e.sort_values(by="Produto", key=lambda s: s.astype(str).str.lower()))
            ce.download_button("⬇️ Exportar CSV", data=df_t[COLUNAS].to_csv(index=False).encode("utf-8-sig"), file_name=f"listai_compras_{date.today().isoformat()}.csv", mime="text/csv", use_container_width=True)
            renderizar_lista_geral_historico(df_t, agrupar_por_data=(ordem == "Mais recentes"))

    with st.expander("🗑️ Excluir vários ou limpar tudo"):
        ops = {i: f"{r['Data'] or 'Sem data'} | {r['Supermercado'] or '-'} | {r['Produto']} | R$ {r['Total']:.2f}" for i, r in df_c.iloc[::-1].iterrows()}
        sels = st.multiselect("Excluir itens específicos:", list(ops.keys()), format_func=lambda i: ops[i])
        if st.button("Excluir selecionados", disabled=not sels):
            excluir_compras_usuario(usuario_atual, ids=sels)
            st.rerun()
        st.divider()
        if st.checkbox("Confirmo apagar TODAS as minhas compras") and st.button("🗑️ Limpar tudo", type="primary"):
            excluir_compras_usuario(usuario_atual, tudo=True)
            st.rerun()


def pagina_precos(ctx):
    usuario_atual, gps_regiao = ctx["usuario"], ctx["gps_regiao"]
    st.subheader("🏆 Banco de Preços por Supermercado")
    df_ord = carregar_comunidade_ordenada()

    favs = carregar_favoritos(usuario_atual)
    alertas = detectar_alertas_oferta(usuario_atual, df_ord, gps_regiao, favoritos=favs)
    with st.expander(f"🔔 Alertas de Oferta & ⭐ Favoritos ({len(alertas)})", expanded=bool(alertas)):
        if alertas:
            for al in alertas:
                selo_al = "⭐ Favorito" if al["eh_favorito"] else "🔥 Oferta"
                eco_al = f" (-{al['desconto_pct']:.0f}% vs média)" if al["desconto_pct"] >= 3 else ""
                st.markdown(
                    f'<div class="listai-alert-card">'
                    f'<div><div class="listai-alert-title">{selo_al}: {html.escape(al["produto"])}</div>'
                    f'<div class="listai-alert-meta">🏪 <strong>{html.escape(al["mercado"])}</strong> · {html.escape(al["regiao"])}{eco_al}</div></div>'
                    f'<div class="listai-alert-price">{formatar_reais(al["preco"])}</div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
        else:
            st.caption("Adicione itens favoritos abaixo ou na sua Lista para monitorar ofertas abaixo da média!")

        with st.container(key="add_lista_row"):
            cf_in, cf_bt = st.columns([5, 1], vertical_alignment="bottom")
            novo_fav = cf_in.text_input("Favoritos", placeholder="Adicionar favorito (ex: Café, Azeite, Arroz)", key="in_novo_fav", label_visibility="collapsed")
            if cf_bt.button("⭐", key="btn_add_fav", type="primary", use_container_width=True, help="Salvar favorito"):
                if novos := [x.strip() for x in (novo_fav or "").split(",") if x.strip()]:
                    salvar_favoritos(usuario_atual, favs + novos)
                    st.session_state["msg_sucesso"] = f"Favorito(s) salvo(s): **{', '.join(novos)}**"
                    st.rerun()

        if favs:
            rem_favs = st.multiselect("⭐ Seus favoritos (desmarque para remover):", favs, default=favs, key="ms_favs_ed")
            if rem_favs != favs:
                salvar_favoritos(usuario_atual, rem_favs)
                st.rerun()

    if df_ord.empty:
        with st.container(border=True):
            st.info("Ainda não há preços compartilhados. Cadastre uma compra em **🛒 Compra**!")
        return

    with st.container(border=True):
        with st.container(key="kpi_4cols_db"):
            c1, c2, c3, c4 = st.columns(4)
            busca = (c1.text_input("🔎 Produto", placeholder="Ex: arroz, café...") or "").strip()
            regs = ["Todas"] + sorted(r for r in df_ord["Região"].dropna().unique() if str(r).strip())
            reg_f = c2.selectbox("📍 Região", regs, index=regs.index(gps_regiao) if gps_regiao in regs else 0, key=f"f_com_{gps_regiao}")
            df_reg = df_ord if reg_f == "Todas" else df_ord[df_ord["Região"] == reg_f]
            mercs = ["Todos"] + sorted(m for m in df_reg["Supermercado"].dropna().unique() if str(m).strip())
            merc_f = c3.selectbox("🏪 Mercado", mercs)
            cats = ["Todas"] + sorted(c for c in df_reg["Categoria"].dropna().unique() if str(c).strip())
            cat_f = c4.selectbox("🏷️ Categoria", cats)

    df_f = df_reg.copy()
    if merc_f != "Todos":
        df_f = df_f[df_f["Supermercado"] == merc_f]
    if cat_f != "Todas":
        df_f = df_f[df_f["Categoria"] == cat_f]
    if busca:
        t = normalizar_texto(busca)
        df_f = df_f[[t in p for p in df_f["Prod_norm"]]]

    if df_f.empty:
        st.warning("Nenhum preço encontrado. Tente ajustar os filtros.")
        return

    df_base = df_f.sort_values(by=["Data_dt", "Preço Unitário"], ascending=[False, True], na_position="last")
    df_db = df_base.drop_duplicates(subset=["Merc_norm", "Região", "Prod_norm"], keep="first").copy()

    min_por_prod = df_db.groupby("Prod_norm")["Preço Unitário"].min().to_dict()
    contar_merc_prod = df_db.groupby("Prod_norm")["Merc_norm"].nunique().to_dict()
    ranking_reg = calcular_ranking_precos_mercados(df_reg)

    with st.container(key="kpi_3cols_db"):
        k1, k2, k3 = st.columns(3)
        k1.metric("🏪 Supermercados", df_db["Supermercado"].nunique())
        k2.metric("📦 Produtos", df_db["Prod_norm"].nunique())
        k3.metric("🏷️ Preços ativos", len(df_db))

    if busca:
        m = df_db.sort_values(by="Preço Unitário", ascending=True).iloc[0]
        menor_p = float(m["Preço Unitário"])
        economia = max(0.0, float(df_db["Preço Unitário"].max()) - menor_p)
        eco_html = f'<span class="listai-eco-pill">Economia de até {formatar_reais(economia)}</span>' if economia > 0.01 else ""
        st.markdown(f'<div class="listai-winner-card"><div><h3>🏆 Melhor oferta: {html.escape(str(m["Produto"]))}</h3><div>🏪 <strong>{html.escape(str(m["Supermercado"] or "Mercado"))}</strong> • {html.escape(str(m["Região"] or ""))}</div>{eco_html}</div><div class="listai-winner-price">{formatar_reais(menor_p)}</div></div>', unsafe_allow_html=True)

    aba_db, aba_geral = st.tabs(["🏪 Por Supermercado (Banco de Dados)", "📋 Tabela Completa"])

    with aba_db:
        grupos = []
        for (merc_nome, reg_nome), grp in df_db.groupby(["Supermercado", "Região"]):
            mn = normalizar_texto(merc_nome)
            info = ranking_reg.get(mn, {})
            wins = sum(
                1 for r in grp.to_dict("records")
                if contar_merc_prod.get(r["Prod_norm"], 1) > 1 and float(r["Preço Unitário"]) <= min_por_prod.get(r["Prod_norm"], 0) + 0.01
            )
            grupos.append({
                "mercado": merc_nome or "Não informado", "regiao": reg_nome or "-",
                "grp": grp.sort_values(by="Produto", key=lambda s: s.astype(str).str.lower()),
                "info": info, "wins": wins, "qtd": len(grp),
                "indice": info.get("indice_pct", 0.0) if info else 0.0, "ult_dt": grp["Data_dt"].max(),
            })

        grupos.sort(key=lambda g: (0 if g["info"] and g["info"].get("tem_comparacao") else 1, g["indice"], -g["wins"], -g["qtd"]))
        lim_db = st.session_state.setdefault("db_limite_mercs", 10)
        abrir_auto = len(grupos) <= 3 or bool(busca)

        for idx, g in enumerate(grupos[:lim_db]):
            selo_txt, selo_cls = classificar_selo_preco(g["info"])
            wins_badge = f'<span class="listai-pill-best">🏆 {g["wins"]} menor(es)</span>' if g["wins"] > 0 else ""
            st.markdown(
                f'<div class="listai-db-head"><div><div class="listai-db-title">🏪 {html.escape(g["mercado"])}</div>'
                f'<div class="listai-db-sub">📍 {html.escape(g["regiao"])} • 📅 Atualizado em {fmt_dt(g["ult_dt"])}</div></div>'
                f'<div class="listai-db-badges"><span class="listai-pill-muted">📦 {g["qtd"]} {"item" if g["qtd"] == 1 else "itens"}</span>{wins_badge}<span class="{selo_cls}">{html.escape(selo_txt)}</span></div></div>',
                unsafe_allow_html=True,
            )
            with st.expander(f"Abrir banco de preços — {g['mercado']} ({g['qtd']})", expanded=(abrir_auto or idx == 0)):
                renderizar_tabela_banco_precos(g["grp"].head(60), min_por_prod, contar_merc_prod, mostrar_mercado=False)

        if len(grupos) > lim_db:
            if st.button(f"🏪 Mostrar mais supermercados ({len(grupos) - lim_db} restantes)", use_container_width=True, key="btn_mais_db_mercs"):
                st.session_state["db_limite_mercs"] = lim_db + 10
                st.rerun()

    with aba_geral:
        co, ce = st.columns([3, 1.3], vertical_alignment="bottom")
        ordem_db = co.radio("Ordenar por:", ["Menor preço", "Mais recentes", "Produto (A–Z)", "Supermercado"], horizontal=True, key="db_ordem_geral")
        if ordem_db == "Menor preço":
            df_g = df_db.sort_values(by=["Preço Unitário", "Data_dt"], ascending=[True, False])
        elif ordem_db == "Mais recentes":
            df_g = df_db.sort_values(by=["Data_dt", "Preço Unitário"], ascending=[False, True], na_position="last")
        elif ordem_db == "Produto (A–Z)":
            df_g = df_db.sort_values(by="Produto", key=lambda s: s.astype(str).str.lower())
        else:
            df_g = df_db.sort_values(by=["Supermercado", "Preço Unitário"], ascending=[True, True])

        df_exp = df_g[["Data", "Região", "Supermercado", "Produto", "Categoria", "Preço Unitário"]].copy()
        ce.download_button("⬇️ Exportar CSV", data=df_exp.to_csv(index=False).encode("utf-8-sig"), file_name=f"listai_precos_{date.today().isoformat()}.csv", mime="text/csv", use_container_width=True)
        renderizar_tabela_banco_precos(df_g.head(80), min_por_prod, contar_merc_prod, mostrar_mercado=True)
        if len(df_g) > 80:
            st.caption(f"Exibindo os primeiros 80 de {len(df_g)} registros. Use os filtros acima para refinar.")

    zap_df = df_db.sort_values(by="Preço Unitário", ascending=True).head(5)
    zap = "\n".join(["🛒 *Melhores preços no Listaí:*", ""] + [f"• *{r['Produto']}*: R$ {r['Preço Unitário']:.2f} ({r['Supermercado']} - {r['Região']})" for r in zap_df.to_dict("records")])
    _renderizar_botoes_compartilhar_lista(zap, "precos", texto_btn="📲 Enviar melhores preços no WhatsApp")

    if usuario_atual in ctx["admins"]:
        with st.expander("👑 Admin — Limpar comunidade"):
            if st.button("Apagar preços compartilhados"):
                limpar_comunidade()
                st.rerun()


def pagina_mercados(ctx):
    usuario_atual, gps_coords, gps_regiao = ctx["usuario"], ctx["gps_coords"], ctx["gps_regiao"]
    st.subheader("🗺️ Mercados da Região")
    raio_atual = int(st.session_state.get("gps_raio_atual", 3))
    if raio_atual not in RAIO_OPCOES:
        raio_atual = 3

    with st.container(border=True):
        raio = st.select_slider("📡 Raio de alcance", options=RAIO_OPCOES, value=raio_atual, format_func=lambda x: RAIO_LABELS.get(x, f"{x} km"))
        st.caption(f"Buscando estabelecimentos em até **{raio} km** de distância.")

        with st.expander("📍 Ativar ou atualizar GPS", expanded=not bool(gps_coords)):
            renderizar_botao_gps(usuario_atual, key_prefix="mkt")
            if gps_coords:
                if st.button(f"🔄 Atualizar em {raio} km ({gps_regiao})", type="secondary", use_container_width=True):
                    with st.spinner(f"Buscando mercados em até {raio} km..."):
                        try:
                            nova = consultar_overpass_mercados(gps_coords[0], gps_coords[1], raio * 1000)
                            if nova:
                                registrar_varios_mercados(gps_regiao, [m["Supermercado"] for m in nova])
                            salvar_preferencias_gps(gps_coords[0], gps_coords[1], gps_regiao, usuario_atual)
                            st.session_state.pop("res_manual", None)
                            st.session_state.update({"gps_detalhes": nova, "gps_mercados": resumir_mercados(nova), "gps_raio_atual": raio, "mkt_limite_exib": 15})
                            st.rerun()
                        except Exception as e:
                            st.warning(f"⚠️ {e}")

        with st.expander("🔎 Buscar Cidade / Bairro / CEP"):
            c1, c2 = st.columns([3, 1], vertical_alignment="bottom")
            reg_b = (c1.text_input("Cidade, Bairro ou CEP", placeholder="Ex: Campinas - Taquaral, 01310-100") or "").strip()
            if c2.button("Buscar", type="primary", use_container_width=True) and reg_b:
                with st.spinner(f"Procurando em até {raio} km..."):
                    try:
                        loc, lm = buscar_supermercados_por_regiao(reg_b, raio * 1000)
                        st.session_state["res_manual"] = {
                            "regiao": reg_b, "nome_local": loc, "lista": lm,
                            "novos": registrar_varios_mercados(reg_b, [m["Supermercado"] for m in lm]) if (loc and lm) else 0,
                        }
                        st.session_state["mkt_limite_exib"] = 15
                        st.rerun()
                    except Exception as e:
                        st.warning(f"⚠️ {e}")

    mercados_reg = carregar_mercados()
    res_m = st.session_state.get("res_manual")
    if isinstance(res_m, dict) and res_m.get("nome_local"):
        reg_exib, det_exib = res_m["regiao"], res_m["lista"]
        st.success(f"📍 Exibindo busca para **{res_m['nome_local']}** ({len(det_exib)} no raio de {raio} km).")
        if gps_regiao and st.button(f"📍 Voltar para minha região ({gps_regiao})", use_container_width=True, key="btn_voltar_gps_reg"):
            st.session_state.pop("res_manual", None)
            st.rerun()
    elif gps_regiao:
        reg_exib, det_exib = gps_regiao, st.session_state.get("gps_detalhes", [])
    else:
        reg_exib = (st.selectbox("📍 Região salva:", sorted(mercados_reg.keys())) or "") if mercados_reg else ""
        det_exib = []

    df_com = carregar_comunidade_ordenada()
    lista_rank = montar_lista_mercados_classificada(reg_exib, det_exib, mercados_reg.get(reg_exib, []), df_com)
    if not lista_rank:
        st.info(f"Nenhum supermercado encontrado em **{reg_exib or 'sua região'}** ainda. Ative seu GPS ou busque sua cidade acima.")
        return

    st.markdown(f"#### 🏆 Ranking da sua região — {html.escape(reg_exib or 'Região')}")
    st.caption("Exibindo somente os supermercados da região atual, ordenados do mais barato ao mais caro.")

    com_mapa = [x for x in lista_rank if x.get("lat") is not None and x.get("lon") is not None]
    aba_lista, aba_mapa = st.tabs([f"📋 Ranking ({len(lista_rank)})", f"🗺️ Mapa ({len(com_mapa)})"])

    with aba_lista:
        medalhas = {0: "🥇", 1: "🥈", 2: "🥉"}
        lim_mkt = st.session_state.setdefault("mkt_limite_exib", 15)
        for idx, m in enumerate(lista_rank[:lim_mkt]):
            info = m.get("preco_info")
            selo_txt, selo_cls = classificar_selo_preco(info)
            pos_txt = medalhas.get(idx, f"{idx + 1}º") if info else "📍"
            rank_cls = "listai-mkt-rank listai-mkt-rank-top" if (info and idx == 0) else "listai-mkt-rank"

            dist_txt = formatar_distancia(m.get("Distância (m)"))
            meta_partes = [p for p in [m.get("Tipo"), f"📏 {dist_txt}" if dist_txt else "", m.get("Endereço") if m.get("Endereço") not in ("-", reg_exib, "") else ""] if p]
            tags_html = f'<span class="{selo_cls}">{html.escape(selo_txt)}</span>'
            if info:
                if info.get("wins", 0) > 0:
                    tags_html += f'<span class="listai-pill-best">🏆 {info["wins"]} menor(es)</span>'
                tags_html += f'<span class="listai-pill-muted">📦 {info["qtd_precos"]} {"preço" if info["qtd_precos"] == 1 else "preços"}</span>'

            with st.container(border=True):
                with st.container(key=f"mkt_card_{idx}"):
                    c_inf, c_act = st.columns([4, 1.3], vertical_alignment="center")
                    c_inf.markdown(
                        f'<div class="listai-mkt-item"><div class="{rank_cls}">{pos_txt}</div>'
                        f'<div class="listai-mkt-info"><div class="listai-mkt-name">{html.escape(m["Supermercado"])}</div>'
                        f'<div class="listai-mkt-meta">{html.escape(" · ".join(meta_partes))}</div>'
                        f'<div class="listai-mkt-tags">{tags_html}</div></div></div>',
                        unsafe_allow_html=True,
                    )
                    if c_act.button("🛒 Comprar aqui", key=f"btn_comprar_mkt_{idx}", use_container_width=True):
                        _abrir_ou_retomar_compra(usuario_atual, m["Supermercado"], reg_exib)

        if len(lista_rank) > lim_mkt:
            if st.button(f"📋 Mostrar mais mercados ({len(lista_rank) - lim_mkt} restantes)", use_container_width=True, key="btn_mais_mkts"):
                st.session_state["mkt_limite_exib"] = lim_mkt + 15
                st.rerun()

    with aba_mapa:
        if com_mapa:
            st.map(pd.DataFrame(com_mapa), latitude="lat", longitude="lon")
        else:
            st.info("Use **📍 Ativar ou atualizar GPS** ou **🔎 Buscar Cidade / Bairro / CEP** para visualizar os pinos no mapa.")


def pagina_perfil(ctx):
    usuario_atual, nome_usuario = ctx["usuario"], ctx["nome"]
    api_key, origem_api = ctx["api_key"], ctx["origem_api"]
    gps_coords, gps_regiao, gps_mercados = ctx["gps_coords"], ctx["gps_regiao"], ctx["gps_mercados"]

    st.subheader("👤 Meu Perfil")
    st.info("ℹ️ **Versão Beta gratuita:** uso liberado durante os testes iniciais; planos ou cobrança poderão ser aplicados após alguns meses.")
    reg_u = dict(obter_perfil_atual(usuario_atual))
    df_p, _ = obter_compras_com_datas(usuario_atual)
    sub_p = f"@{usuario_atual}" + (f" • Desde {reg_u['criado_em']}" if reg_u.get("criado_em") else "")

    if modo_offline_forcado():
        st.caption("📴 **Modo Offline Local ativo** (`LISTAI_OFFLINE=1`) — tudo salvo diretamente neste aparelho/PC.")
    elif supabase_ativo():
        st.caption("☁️ Banco na nuvem: **Supabase conectado**")
    else:
        st.caption("💾 **Armazenamento Local (Offline)** — configure `SUPABASE_URL` e `SUPABASE_KEY` nos Secrets se quiser sincronizar na nuvem.")

    with st.container(border=True):
        if err_f := st.session_state.pop("msg_foto_erro", None):
            st.warning(err_f)
        with st.container(key="perfil_hero_top"):
            c_av, c_inf = st.columns([1, 5], vertical_alignment="center")
            with c_av:
                with st.container(key="avatar_clicavel"):
                    st.markdown(f'<div class="listai-avatar-wrap">{avatar_html(nome_usuario, usuario_atual, 78, True)}<span class="listai-cam-badge">📷</span></div>', unsafe_allow_html=True)
                    f_up = st.file_uploader("Foto", type=None, label_visibility="collapsed", key=f"up_foto_{st.session_state.get('foto_versao', 0)}")
                    _processar_upload_foto_perfil(f_up, usuario_atual)
            with c_inf:
                st.markdown(f'<div class="listai-profile-info"><h3>{html.escape(nome_usuario)}</h3><span>{html.escape(sub_p)}</span><span class="listai-foto-dica">📷 Toque na foto ou use o botão abaixo</span></div>', unsafe_allow_html=True)
                if carregar_foto_perfil_base64(usuario_atual) is not None and not st.session_state.get("editando_foto"):
                    with st.container(key="foto_btns_row"):
                        b_aj, b_rm = st.columns(2)
                        if b_aj.button("✂️ Ajustar", key="btn_ajustar_foto", use_container_width=True):
                            if orig := carregar_foto_original_bytes(usuario_atual):
                                try:
                                    if base_ed := preparar_imagem_base(orig):
                                        limpar_estado_editor_foto()
                                        st.session_state.update({"foto_rascunho": base_ed, "editando_foto": True})
                                        st.rerun()
                                except ValueError:
                                    pass
                            st.warning("Para ajustar, envie a foto novamente abaixo.")
                        if b_rm.button("🗑️ Remover", key="btn_remover_foto", use_container_width=True):
                            remover_foto_perfil(usuario_atual)
                            st.session_state.pop("ultima_foto_hash", None)
                            st.session_state.update({"foto_versao": st.session_state.get("foto_versao", 0) + 1, "msg_sucesso": "Foto removida."})
                            st.rerun()

        if not st.session_state.get("editando_foto"):
            with st.expander("📷 Escolher / Enviar foto da galeria", expanded=False):
                st.caption("Selecione uma foto do celular (JPG, PNG, WEBP ou HEIC):")
                f_up_vis = st.file_uploader(
                    "Escolher imagem",
                    type=None,
                    label_visibility="collapsed",
                    key=f"up_foto_vis_{st.session_state.get('foto_versao', 0)}",
                )
                _processar_upload_foto_perfil(f_up_vis, usuario_atual)

        if st.session_state.get("editando_foto") and (rascunho := st.session_state.get("foto_rascunho")):
            renderizar_editor_foto_perfil(usuario_atual, rascunho)

        with st.container(key="kpi_2cols_perfil"):
            pm1, pm2 = st.columns(2)
            pm1.metric("🛍️ Compras", len(df_p))
            pm2.metric("💰 Acumulado", formatar_reais(float(df_p["Total"].sum()) if not df_p.empty else 0.0))

    c_esq, c_dir = st.columns(2)
    with c_esq:
        with st.container(border=True):
            st.markdown("#### 📋 Informações Pessoais")
            with st.form("form_perfil_usuario", border=False):
                p_nome = st.text_input("Nome completo *", value=reg_u.get("nome", nome_usuario))
                p_email = st.text_input("E-mail", value=reg_u.get("email", ""))
                p_tel = st.text_input("WhatsApp", value=reg_u.get("telefone", ""))
                p_cid = st.text_input("Cidade / Bairro", value=reg_u.get("cidade", ""))
                if st.form_submit_button("💾 Salvar", type="primary", use_container_width=True):
                    nome_ok = (p_nome or "").strip()
                    if len(nome_ok) < 2:
                        st.warning("Informe seu nome completo.")
                    else:
                        reg_u.update({
                            "nome": nome_ok,
                            "email": (p_email or "").strip(),
                            "telefone": (p_tel or "").strip(),
                            "cidade": (p_cid or "").strip(),
                        })
                        salvar_usuario_unico(usuario_atual, reg_u)
                        st.session_state.update({"nome_usuario": nome_ok, "msg_sucesso": "Informações salvas!"})
                        st.rerun()

        with st.expander("💡 Lembrete e Pergunta de Recuperação", expanded=not bool(reg_u.get("lembrete") or reg_u.get("resposta_seg_hash"))):
            with st.form("form_recuperacao_perfil", border=False):
                r_lemb = st.text_input("Lembrete / dica da senha", value=reg_u.get("lembrete", ""), placeholder="Ex: Nome do pet + ano")
                perg_at = reg_u.get("pergunta_seg", PERGUNTAS_SEGURANCA[0])
                r_perg = st.selectbox("Pergunta secreta", PERGUNTAS_SEGURANCA, index=PERGUNTAS_SEGURANCA.index(perg_at) if perg_at in PERGUNTAS_SEGURANCA else 0)
                r_resp = st.text_input("Resposta secreta", placeholder="Já configurada (digite apenas para trocar)" if reg_u.get("resposta_seg_hash") else "Digite sua resposta secreta")
                if st.form_submit_button("💾 Salvar recuperação", use_container_width=True):
                    reg_u.update({"lembrete": (r_lemb or "").strip(), "pergunta_seg": r_perg})
                    if (r_resp or "").strip():
                        reg_u["resposta_seg_hash"] = gerar_hash_senha(normalizar_texto(r_resp))
                    salvar_usuario_unico(usuario_atual, reg_u)
                    st.session_state["msg_sucesso"] = "Configurações de recuperação salvas!"
                    st.rerun()

        with st.expander("🔒 Alterar Senha"):
            with st.form("form_trocar_senha", clear_on_submit=True, border=False):
                s_at = st.text_input("Senha atual", type="password")
                s_nv = st.text_input("Nova senha", type="password", placeholder="Mín. 8 caracteres")
                s_cf = st.text_input("Confirmar senha", type="password", placeholder="Repita a nova senha")
                if st.form_submit_button("Atualizar senha", use_container_width=True):
                    s_at_v = s_at or ""
                    s_nv_v = s_nv or ""
                    s_cf_v = s_cf or ""
                    if not verificar_senha(s_at_v, reg_u.get("hash", "")):
                        st.error("Senha atual incorreta.")
                    elif len(s_nv_v) < 8:
                        st.warning("A nova senha deve ter no mínimo 8 caracteres.")
                    elif s_nv_v != s_cf_v:
                        st.error("As senhas não coincidem.")
                    else:
                        atualizar_campos_perfil(usuario_atual, senha_hash=gerar_hash_senha(s_nv_v))
                        st.session_state["msg_sucesso"] = "Senha atualizada!"
                        st.rerun()

        with st.expander("🗑️ Excluir minha conta e dados", expanded=False):
            st.warning(
                "Esta ação é **permanente**. Todos os seus dados de perfil, compras, lista pessoal, foto e localização GPS serão apagados e não poderão ser recuperados."
            )
            with st.form("form_excluir_conta_perfil", border=False):
                senha_del = st.text_input("Digite sua senha atual para confirmar", type="password", placeholder="Sua senha")
                conf_del = st.checkbox("Sim, quero excluir minha conta permanentemente", value=False)
                if st.form_submit_button("🗑️ Excluir conta definitivamente", type="primary", use_container_width=True):
                    if not conf_del:
                        st.warning("Marque a caixa de confirmação acima.")
                    elif not verificar_senha(senha_del or "", reg_u.get("hash", "")):
                        st.error("Senha incorreta.")
                    else:
                        try:
                            excluir_conta_usuario(usuario_atual)
                            limpar_estado_usuario(incluir_auth=True)
                            st.session_state["msg_login_ok"] = "Sua conta e todos os seus dados foram excluídos permanentemente."
                            st.rerun()
                        except Exception as err_del:
                            st.error(f"⚠️ Não foi possível excluir a conta: {err_del}")

    with c_dir:
        renderizar_painel_limite_mensal(usuario_atual, "perfil", expandir_config=True)
        with st.container(border=True):
            st.markdown("#### 📍 Localização GPS")
            if gps_coords:
                if gps_mercados and gps_mercados[0][1] is not None:
                    st.success(f"📌 **{gps_regiao}** · Mais próximo: **{gps_mercados[0][0]} ({formatar_distancia(gps_mercados[0][1])})**")
                else:
                    st.info(f"📌 Região: **{gps_regiao}**")
            with st.expander("📡 Atualizar localização GPS", expanded=not bool(gps_coords)):
                renderizar_botao_gps(usuario_atual, key_prefix="perfil")

        with st.expander("💾 Modo Offline & Backup de Dados", expanded=False):
            st.caption("Exporte seus dados para guardar uma cópia no celular/PC ou transferir para uma instalação offline.")
            st.download_button(
                "⬇️ Baixar Backup Completo (.json)",
                data=exportar_backup_usuario_json(usuario_atual),
                file_name=f"listai_backup_{usuario_atual}_{date.today().isoformat()}.json",
                mime="application/json",
                use_container_width=True,
            )
            up_bkp = st.file_uploader("Restaurar de um backup (.json)", type=["json"], key="up_backup_json")
            if up_bkp is not None and st.button("♻️ Restaurar backup agora", type="primary", use_container_width=True, key="btn_restaurar_bkp"):
                try:
                    qc, qp_b = importar_backup_usuario_json(usuario_atual, up_bkp.getvalue())
                    st.session_state["msg_sucesso"] = f"Backup restaurado! **{qc}** compras e **{qp_b}** itens na lista."
                    st.rerun()
                except Exception as err_bkp:
                    st.error(f"⚠️ Erro ao restaurar backup: {err_bkp}")

        with st.expander("⚙️ Inteligência Artificial (API Gemini)", expanded=not bool(api_key)):
            if api_key and origem_api == "secrets":
                st.success("API Gemini conectada pelo servidor.")
            else:
                if api_key:
                    st.success("API Gemini conectada na sessão.")
                with st.form("form_gemini_perfil", border=False):
                    nk = st.text_input("Chave API Gemini", value=st.session_state.get("gemini_api_key_usuario", ""), type="password", placeholder="Cole sua GEMINI_API_KEY")
                    if st.form_submit_button("Salvar chave IA", use_container_width=True):
                        nk_ok = (nk or "").strip()
                        st.session_state.update({"gemini_api_key_usuario": nk_ok, "msg_sucesso": "Chave salva!" if nk_ok else "Chave removida."})
                        st.rerun()

    if usuario_atual in ctx["admins"]:
        with st.expander("👑 Admin — Anúncios, Carrossel Topo e Script CPM"):
            ads_salvos, tab_ok = carregar_anuncios_cadastrados()
            if supabase_ativo() and not tab_ok:
                st.warning("Tabela `anuncios` ainda não criada no Supabase. Rode o SQL da tabela `anuncios` no SQL Editor para salvar seus links na nuvem.")
            with st.form("form_admin_novo_anuncio", clear_on_submit=True, border=False):
                ad_tit = st.text_input("Título *", placeholder="Ex: 🔥 Sabão Omo 2,4kg em Oferta")
                ad_desc = st.text_input("Descrição *", placeholder="Ex: Desconto exclusivo na Amazon com frete grátis")
                ad_url = st.text_input("Link de Afiliado / Parceiro *", placeholder="https://amzn.to/...")
                a_c1, a_c2 = st.columns(2)
                ad_cat = a_c1.selectbox("Categoria alvo", ["Geral"] + LISTA_CATEGORIAS)
                ad_reg = a_c2.text_input("Região alvo (opcional)", placeholder="Ex: Itajaí (vazio = todas)")
                b_c1, b_c2 = st.columns(2)
                ad_btn = b_c1.text_input("Nome da Loja / Botão", value="Ver Oferta")
                ad_cup = b_c2.text_input("Cupom (opcional)", placeholder="Ex: LISTAI10")
                i_c1, i_c2 = st.columns(2)
                ad_img = i_c1.text_input("URL da Imagem (carrossel topo)", placeholder="https://.../foto.jpg")
                ad_desc_tag = i_c2.text_input("Selo de desconto (topo)", placeholder="Ex: -10%")
                ad_script = st.text_area("Script HTML CPM (opcional — Adsterra / Monetag / Adcash)", placeholder="<script>...</script>", height=70)
                if st.form_submit_button("➕ Publicar Anúncio", type="primary", use_container_width=True):
                    tit_ok = (ad_tit or "").strip()
                    url_ok = (ad_url or "").strip()
                    scr_ok = (ad_script or "").strip()
                    if not tit_ok or (not url_ok and not scr_ok):
                        st.warning("Informe o título e o link (https://...) ou um Script HTML.")
                    else:
                        try:
                            salvar_anuncio_admin(
                                tit_ok, (ad_desc or "").strip(), (ad_btn or "").strip(), url_ok,
                                ad_cat, (ad_reg or "").strip(), (ad_cup or "").strip(),
                                (ad_img or "").strip(), (ad_desc_tag or "").strip(), scr_ok,
                            )
                            st.session_state["msg_sucesso"] = f"Anúncio **{tit_ok}** publicado!"
                            st.rerun()
                        except Exception as err_ad:
                            st.error(str(err_ad))

            if ads_salvos:
                st.divider()
                st.caption(f"**{len(ads_salvos)} anúncio(s) ativo(s):**")
                for ad_i in ads_salvos:
                    with st.container(key=f"adm_ad_row_{ad_i['id']}"):
                        ca_i, ca_d = st.columns([6, 1])
                        reg_lbl = f"📍 {ad_i['regiao']}" if ad_i.get("regiao") else "🌎 Todas"
                        tipo_lbl = "📡 CPM" if ad_i.get("script_html") else f"`{ad_i['categoria']}`"
                        ca_i.markdown(f"**{html.escape(ad_i['titulo'])}** · {tipo_lbl} · {html.escape(reg_lbl)}")
                        if ca_d.button("🗑️", key=f"btn_del_ad_{ad_i['id']}", help="Remover anúncio", use_container_width=True):
                            remover_anuncio_admin(ad_i["id"])
                            st.rerun()
            else:
                st.caption("Nenhum anúncio próprio cadastrado ainda — exibindo ofertas padrão.")

        with st.expander("👑 Admin — Usuários"):
            lista_adm = listar_usuarios_admin()
            st.metric("Total", len(lista_adm))
            st.dataframe(pd.DataFrame(lista_adm), hide_index=True, use_container_width=True)
            if lista_adm:
                with st.form("form_admin_reset_senha", border=False):
                    adm_u = st.selectbox("Redefinir senha do usuário", [u["Usuário"] for u in lista_adm])
                    adm_s = st.text_input("Nova senha provisória", type="password", placeholder="Mín. 8 caracteres")
                    if st.form_submit_button("Redefinir senha", use_container_width=True):
                        adm_s_ok = adm_s or ""
                        if len(adm_s_ok) < 8:
                            st.warning("A senha deve ter no mínimo 8 caracteres.")
                        elif adm_u:
                            atualizar_campos_perfil(adm_u, senha_hash=gerar_hash_senha(adm_s_ok))
                            st.session_state["msg_sucesso"] = f"Senha de **@{adm_u}** redefinida!"
                            st.rerun()

    renderizar_tutorial_app()
    renderizar_termos_app()

    if st.button("🚪 Sair da conta", type="secondary", use_container_width=True, key="perfil_logout"):
        limpar_estado_usuario(incluir_auth=True)
        st.rerun()


def _executar_app():
    exibir_paginas_publicas_loja()

    if not st.session_state.get("autenticado", False):
        exibir_tela_login()
        st.stop()

    usuario_atual = str(st.session_state.get("usuario_logado") or "usuario")
    nome_usuario = str(st.session_state.get("nome_usuario") or usuario_atual)

    if st.session_state.get("gps_usuario_owner") != usuario_atual:
        limpar_estado_usuario(incluir_auth=False)
        prefs = carregar_preferencias_gps(usuario_atual)
        if prefs.get("lat") is not None and prefs.get("lon") is not None:
            rs = prefs.get("regiao", "")
            st.session_state.update({
                "gps_coords": (float(prefs["lat"]), float(prefs["lon"])),
                "gps_regiao": rs,
                "gps_mercados": [(m, None) for m in carregar_mercados().get(rs, [])],
                "gps_raio_atual": 3,
                "regiao_para_selecionar": rs,
            })
        st.session_state["gps_usuario_owner"] = usuario_atual

    if st.session_state.get("pagina_atual") not in (PAGINAS + [PAGINA_PERFIL]):
        st.session_state["pagina_atual"] = PAGINAS[0]
    for k, v in [
        ("form_versao", 0), ("valor_produto", ""), ("valor_quantidade", 1),
        ("valor_preco", 1.00), ("valor_categoria", "✨ Automática"), ("valor_supermercado", ""),
        ("compra_ativa", False), ("compra_sessao_ids", []), ("compra_ativa_merc", ""), ("compra_ativa_regiao", ""),
    ]:
        st.session_state.setdefault(k, v)

    api_key, origem_api = obter_api_key_gemini()
    if st.session_state.pop("rolar_topo", False):
        rolar_para_topo()

    ctx = {
        "usuario": usuario_atual,
        "nome": nome_usuario,
        "api_key": api_key,
        "origem_api": origem_api,
        "gps_coords": st.session_state.get("gps_coords"),
        "gps_regiao": st.session_state.get("gps_regiao", ""),
        "gps_mercados": st.session_state.get("gps_mercados", []),
        "admins": obter_usuarios_admin(),
    }

    if st.query_params.get("app") == "playstore":
        st.session_state["eh_app_android"] = True
    eh_app_android = bool(st.session_state.get("eh_app_android", False))

    renderizar_topo_nubank(ctx["nome"], ctx["usuario"], ctx["gps_regiao"])
    if not eh_app_android:
        exibir_banner_anuncio_topo()
    renderizar_barra_navegacao()

    if msg := st.session_state.pop("msg_sucesso", None):
        st.success(msg)
    if msg_lim := st.session_state.pop("msg_limite_alerta", None):
        st.warning(msg_lim)

    {
        PAGINAS[0]: pagina_compra,
        PAGINAS[1]: pagina_lista,
        PAGINAS[2]: pagina_graficos,
        PAGINAS[3]: pagina_historico,
        PAGINAS[4]: pagina_precos,
        PAGINAS[5]: pagina_mercados,
        PAGINA_PERFIL: pagina_perfil,
    }[st.session_state["pagina_atual"]](ctx)

    if not eh_app_android:
        exibir_rodape_anuncio(ctx["gps_regiao"])


_executar_app()