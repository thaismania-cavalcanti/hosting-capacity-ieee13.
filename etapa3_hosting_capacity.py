"""
Etapa 3 - Capacidade de hospedagem (hosting capacity) de geração fotovoltaica
no alimentador IEEE 13 barras.

Método:
  - Um sistema FV trifásico (fator de potência 1) é ligado na BARRA_FV.
  - A potência é aumentada em passos de PASSO_KW.
  - A cada passo, o circuito é recompilado e o fluxo de potência é resolvido
    (com os reguladores atuando).
  - Critérios de violação:
      * tensão acima de 1,05 pu (PRODIST Módulo 8) em qualquer nó,
        exceto a saída do regulador (RG60), que é ponto de controle;
      * carregamento de alguma linha acima de 100% da corrente nominal.
  - A capacidade de hospedagem é a maior potência sem nenhuma violação.

Saídas:
  resultados/hosting_capacity_<barra>.csv
  resultados/hosting_capacity_<barra>.png
"""

from pathlib import Path

import matplotlib.pyplot as plt
import opendssdirect as dss
import pandas as pd

PASTA = Path(__file__).resolve().parent
ARQUIVO_DSS = PASTA / "dados" / "IEEE13Nodeckt.dss"
PASTA_RESULTADOS = PASTA / "resultados"
PASTA_RESULTADOS.mkdir(exist_ok=True)

BARRA_FV = "675"      # fim do tronco principal; teste também 675 e 634
KV_BARRA = 4.16       # use 0.48 se escolher a barra 634
PASSO_KW = 100
MAX_KW = 8000

V_MAX = 1.05
NOS_IGNORADOS = ("rg60",)   # saída do regulador
LINHAS_IGNORADAS = ("671692",)  # chave, não é linha


def simular(p_kw):
    """Compila o circuito, adiciona o FV com p_kw e resolve o fluxo."""
    dss.Text.Command(f'compile "{ARQUIVO_DSS}"')
    if p_kw > 0:
        dss.Text.Command(
            f"New PVSystem.FV phases=3 bus1={BARRA_FV} kV={KV_BARRA} "
            f"kVA={p_kw * 1.1:.1f} Pmpp={p_kw} irradiance=1 pf=1 "
            f"%cutin=0.1 %cutout=0.1"
        )
    dss.Solution.Solve()
    return dss.Solution.Converged()


def tensao_maxima():
    """Maior tensão (pu) entre os nós monitorados e o nó onde ela ocorre."""
    nos = dss.Circuit.AllNodeNames()
    tensoes = dss.Circuit.AllBusMagPu()
    monitorados = [(n, v) for n, v in zip(nos, tensoes) if not n.startswith(NOS_IGNORADOS)]
    return max(monitorados, key=lambda par: par[1])


def carregamento_maximo():
    """Maior carregamento (% da corrente nominal) entre as linhas."""
    maior = ("", 0.0)
    for nome in dss.Lines.AllNames():
        if nome.lower() in LINHAS_IGNORADAS:
            continue
        dss.Circuit.SetActiveElement(f"Line.{nome}")
        n_fases = dss.CktElement.NumPhases()
        correntes = dss.CktElement.CurrentsMagAng()[0::2][:n_fases]  # terminal 1
        i_nominal = dss.CktElement.NormalAmps()
        if i_nominal <= 0:
            continue
        carregamento = 100 * max(correntes) / i_nominal
        if carregamento > maior[1]:
            maior = (nome, carregamento)
    return maior


linhas = []
for p_kw in range(0, MAX_KW + PASSO_KW, PASSO_KW):
    if not simular(p_kw):
        print(f"{p_kw} kW: fluxo não convergiu, parando aqui.")
        break
    no_vmax, vmax = tensao_maxima()
    linha_max, carga_max = carregamento_maximo()
    perdas = dss.Circuit.Losses()
    perdas_kw = (perdas.real if isinstance(perdas, complex) else perdas[0]) / 1000
    linhas.append({
        "fv_kw": p_kw,
        "perdas_kw": perdas_kw,
        "v_max_pu": vmax,
        "no_v_max": no_vmax,
        "carregamento_max_pct": carga_max,
        "linha_mais_carregada": linha_max,
        "violacao_tensao": vmax > V_MAX,
        "violacao_carregamento": carga_max > 100,
    })

df = pd.DataFrame(linhas)
df["violacao"] = df["violacao_tensao"] | df["violacao_carregamento"]
df.to_csv(PASTA_RESULTADOS / f"hosting_capacity_{BARRA_FV}.csv", index=False, sep=";", decimal=",")

# Capacidade de hospedagem = última potência antes da primeira violação
violacoes = df[df["violacao"]]
if violacoes.empty:
    hc_kw = df["fv_kw"].max()
    print(f"Sem violações até {hc_kw} kW. Aumente MAX_KW para achar o limite.")
elif violacoes.iloc[0]["fv_kw"] == 0:
    base = violacoes.iloc[0]
    raise SystemExit(
        "A rede já tem violação SEM FV: "
        f"tensão máx. {base['v_max_pu']:.4f} pu ({base['no_v_max']}), "
        f"carregamento máx. {base['carregamento_max_pct']:.0f}% ({base['linha_mais_carregada']}). "
        "Confira os dados do circuito antes de calcular a capacidade."
    )
else:
    primeira = violacoes.iloc[0]
    hc_kw = primeira["fv_kw"] - PASSO_KW
    motivo = []
    if primeira["violacao_tensao"]:
        motivo.append(f"sobretensão de {primeira['v_max_pu']:.4f} pu no nó {primeira['no_v_max']}")
    if primeira["violacao_carregamento"]:
        motivo.append(
            f"sobrecarga de {primeira['carregamento_max_pct']:.0f}% na linha {primeira['linha_mais_carregada']}"
        )
    print(f"Barra {BARRA_FV}: capacidade de hospedagem = {hc_kw} kW")
    print(f"Primeira violação em {primeira['fv_kw']} kW: " + " e ".join(motivo))

# Gráfico
fig, ax1 = plt.subplots(figsize=(10, 5))
ax1.plot(df["fv_kw"], df["v_max_pu"], color="tab:blue", label="Tensão máxima (pu)")
ax1.axhline(V_MAX, color="tab:blue", linestyle="--", linewidth=1)
ax1.set_xlabel("Potência FV na barra " + BARRA_FV + " (kW)")
ax1.set_ylabel("Tensão máxima (pu)", color="tab:blue")

ax2 = ax1.twinx()
ax2.plot(df["fv_kw"], df["carregamento_max_pct"], color="tab:orange", label="Carregamento máximo (%)")
ax2.axhline(100, color="tab:orange", linestyle="--", linewidth=1)
ax2.set_ylabel("Carregamento máximo das linhas (%)", color="tab:orange")

ax1.axvline(hc_kw, color="gray", linestyle=":", linewidth=1.5)
ax1.text(hc_kw, ax1.get_ylim()[1], f"  HC = {hc_kw} kW", va="top", color="gray")
ax1.set_title(f"IEEE 13 barras - capacidade de hospedagem de FV na barra {BARRA_FV}")
ax1.grid(alpha=0.3)
fig.tight_layout()
fig.savefig(PASTA_RESULTADOS / f"hosting_capacity_{BARRA_FV}.png", dpi=150)

# Gráfico das perdas (curva em "U")
fig2, ax3 = plt.subplots(figsize=(10, 4))
ax3.plot(df["fv_kw"], df["perdas_kw"], color="tab:green")
idx_min = df["perdas_kw"].idxmin()
ax3.scatter(df.loc[idx_min, "fv_kw"], df.loc[idx_min, "perdas_kw"], color="tab:green", zorder=3)
ax3.annotate(
    f"mínimo: {df.loc[idx_min, 'perdas_kw']:.1f} kW com {df.loc[idx_min, 'fv_kw']} kW de FV",
    (df.loc[idx_min, "fv_kw"], df.loc[idx_min, "perdas_kw"]),
    textcoords="offset points", xytext=(10, 10),
)
ax3.set_xlabel("Potência FV na barra " + BARRA_FV + " (kW)")
ax3.set_ylabel("Perdas técnicas (kW)")
ax3.set_title("Perdas do alimentador em função da geração FV")
ax3.grid(alpha=0.3)
fig2.tight_layout()
fig2.savefig(PASTA_RESULTADOS / f"perdas_{BARRA_FV}.png", dpi=150)

print(f"Perdas sem FV: {df.loc[0, 'perdas_kw']:.1f} kW | "
      f"mínimo: {df.loc[idx_min, 'perdas_kw']:.1f} kW com {df.loc[idx_min, 'fv_kw']} kW de FV")
print(f"Arquivos salvos em: {PASTA_RESULTADOS}")
plt.show()