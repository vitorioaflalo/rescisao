import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import date, timedelta
import calendar

# Configura layout da pagina
st.set_page_config(page_title="Simulador de Rescisão", layout="wide")
st.title("Simulador de Sobrevivência Financeira")

# Parametros fixos
data_admissao = date(2025, 8, 14)
sal_inicial = 2100.00
sal_atual = 4728.00
data_promo = date(2026, 4, 1)
dinheiro_guardado = 9996.00
imposto_renda = 0.15
valor_aluguel = 1500.00

# Entradas do usuario via barra lateral
st.sidebar.header("Parâmetros da Simulação")

data_saida = st.sidebar.date_input(
    "Data de Saída", 
    value=date(2026, 8, 3), 
    min_value=date(2026, 8, 3)
)

# Verifica se a data cai nos 5 primeiros dias do mes
adicionar_salario_anterior = data_saida.day <= 5
salario_liquido_estimado = sal_atual * 0.85

if adicionar_salario_anterior:
    st.sidebar.markdown(f"**\\* Salário líquido do mês anterior (estimado em R$ {salario_liquido_estimado:.2f}) incluído no capital inicial.**")
    capital_salario_anterior = salario_liquido_estimado
else:
    capital_salario_anterior = 0

# Checkbox para inclusao do dinheiro guardado
usar_dinheiro_guardado = st.sidebar.checkbox(
    f"Incluir dinheiro guardado (R$ {dinheiro_guardado:.2f})", 
    value=True
)

retirada_mensal = st.sidebar.slider(
    "Retirada Mensal Base (R$)",
    min_value=200, max_value=1500, step=50, value=1000
)

meses_aluguel = st.sidebar.slider(
    "Meses pagando aluguel (R$ 1500/mês)", 
    min_value=0, max_value=4, step=1, value=0
)

opcao_seguro = st.sidebar.selectbox(
    "Seguro Desemprego (R$ por 4 meses)", 
    [0, 1813, 2518]
)

rendimento_mensal_pct = st.sidebar.selectbox(
    "Rendimento Mensal Esperado (%)",
    [0.75, 0.80, 0.90, 1.00]
)

# Motor de calculo trabalhista
anos_completos = (data_saida - data_admissao).days // 365
dias_aviso = min(30 + 3 * anos_completos, 90)
data_fim_projetada = data_saida + timedelta(days=dias_aviso)

dias_mes_saida = calendar.monthrange(data_saida.year, data_saida.month)[1]
saldo_salario = (sal_atual / dias_mes_saida) * data_saida.day

aviso_previo_indenizado = (sal_atual / 30) * dias_aviso

meses_13 = 0
for m in range(1, 13):
    if m < data_saida.month:
        meses_13 += 1
    elif m == data_saida.month:
        if data_fim_projetada.month > m or data_fim_projetada.day >= 15:
            meses_13 += 1
    elif m > data_saida.month:
        if data_fim_projetada.month > m:
            meses_13 += 1
        elif data_fim_projetada.month == m and data_fim_projetada.day >= 15:
            meses_13 += 1

valor_13 = (sal_atual / 12) * meses_13

total_meses_ferias = 0
temp_date = data_admissao
while True:
    nm = temp_date.month + 1 if temp_date.month < 12 else 1
    ny = temp_date.year if temp_date.month < 12 else temp_date.year + 1
    proximo_marco = date(ny, nm, 14)
    
    if proximo_marco <= data_fim_projetada:
        total_meses_ferias += 1
        temp_date = proximo_marco
    else:
        dias_restantes = (data_fim_projetada - temp_date).days
        if dias_restantes >= 15:
            total_meses_ferias += 1
        break

meses_vencidos = 12 if total_meses_ferias >= 12 else 0
meses_proporcionais = total_meses_ferias - meses_vencidos

ferias_vencidas = (sal_atual / 12) * meses_vencidos * (4/3)
ferias_proporcionais = (sal_atual / 12) * meses_proporcionais * (4/3)

fgts_ago_2025 = (sal_inicial * (18/31)) * 0.08
fgts_fase1 = 7 * sal_inicial * 0.08

meses_fase2 = 0
for ano in range(2026, data_saida.year + 1):
    m_ini = 4 if ano == 2026 else 1
    m_fim = data_saida.month - 1 if ano == data_saida.year else 12
    for m in range(m_ini, m_fim + 1):
        meses_fase2 += 1

fgts_fase2 = meses_fase2 * sal_atual * 0.08
fgts_rescisao = (saldo_salario + aviso_previo_indenizado + valor_13) * 0.08
fgts_acumulado = fgts_ago_2025 + fgts_fase1 + fgts_fase2 + fgts_rescisao
multa_fgts = fgts_acumulado * 0.40

desconto_inss = (saldo_salario + valor_13) * 0.11

rescisao_liquida = (saldo_salario + aviso_previo_indenizado + valor_13 + ferias_vencidas + ferias_proporcionais) - desconto_inss
saldo_total_disponivel = rescisao_liquida + fgts_acumulado + multa_fgts

# Motor de projecao financeira
rendimento_decimal = rendimento_mensal_pct / 100
capital_guardado_aplicado = dinheiro_guardado if usar_dinheiro_guardado else 0
saldo_atual = saldo_total_disponivel + capital_guardado_aplicado + capital_salario_anterior
meses_proj = []
mes = 1

while saldo_atual > 0 and mes <= 120:
    rendimento_bruto = saldo_atual * rendimento_decimal
    rendimento_liquido = rendimento_bruto * (1 - imposto_renda)
    
    entrada_seguro = opcao_seguro if mes <= 4 else 0
    saida_aluguel = valor_aluguel if mes <= meses_aluguel else 0
    saida_total = retirada_mensal + saida_aluguel
    
    saldo_final = saldo_atual + rendimento_liquido + entrada_seguro - saida_total
    
    if saldo_final < 0:
        saldo_final = 0

    meses_proj.append({
        "Mês": mes,
        "Saldo Inicial": round(saldo_atual, 2),
        "Rendimento Líquido": round(rendimento_liquido, 2),
        "Entrada Seguro": round(entrada_seguro, 2),
        "Saída Aluguel": round(saida_aluguel, 2),
        "Retirada Base": round(retirada_mensal, 2),
        "Saldo Final": round(saldo_final, 2)
    })
    
    saldo_atual = saldo_final
    mes += 1

df_simulacao = pd.DataFrame(meses_proj)

# Interface
col1, col2, col3 = st.columns(3)
col1.metric("Rescisão Líquida + FGTS Recalculado", f"R$ {saldo_total_disponivel:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))
col2.metric("Capital Inicial Total", f"R$ {(saldo_total_disponivel + capital_guardado_aplicado + capital_salario_anterior):,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))
col3.metric("Meses de Sobrevivência", f"{len(df_simulacao)}")

st.markdown("---")

st.subheader("Detalhamento da Rescisão Calculada")
rescisao_detalhada = {
    "Rubrica": [
        "Saldo de Salário", "Aviso Prévio Indenizado", "13º Salário Proporcional", 
        "Férias Vencidas (+1/3)", "Férias Proporcionais (+1/3)", "Desconto INSS (Estimado)",
        "FGTS Acumulado (Saque)", "Multa Rescisória (40% FGTS)"
    ],
    "Valor (R$)": [
        round(saldo_salario, 2), round(aviso_previo_indenizado, 2), round(valor_13, 2),
        round(ferias_vencidas, 2), round(ferias_proporcionais, 2), round(-desconto_inss, 2),
        round(fgts_acumulado, 2), round(multa_fgts, 2)
    ]
}
st.table(pd.DataFrame(rescisao_detalhada))

st.markdown("---")

st.subheader("Decaimento do Saldo ao Longo do Tempo")
fig = px.line(df_simulacao, x="Mês", y="Saldo Final", markers=True)
st.plotly_chart(fig, use_container_width=True)

st.subheader("Histórico de Caixa Mensal")
st.dataframe(df_simulacao, use_container_width=True, hide_index=True)