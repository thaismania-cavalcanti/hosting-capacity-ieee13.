from pathlib import Path

import matplotlib.pyplot as plt
import opendssdirect as dss
import pandas as pd

PASTA = Path(__file__).resolve().parent
ARQUIVO_DSS = PASTA / "dados" / "IEEE13Nodeckt.dss"
PASTA_RESULTADOS = PASTA / "resultados"
PASTA_RESULTADOS.mkdir(exist_ok=True)

V_MIN, V_MAX = 0.93, 1.05  # faixa adequada do PRODIST Módulo 8 (MT)


def _par(valor):
    """Converte o retorno do OpenDSSDirect (complexo ou [re, im]) para (re, im)."""
    if isinstance(valor, complex):
        return valor.real, valor.imag
    return valor[0], valor[1]


# 1) Compilar e resolver o circuito
dss.Text.Command(f'compile "{ARQUIVO_DSS}"')
dss.Solution.Solve()

if not dss.Solution.Converged():
    raise SystemExit("O fluxo de potência não convergiu.")

# 2) Resultados gerais
p_kw, q_kvar = _par(dss.Circuit.TotalPower())
perdas_w, perdas_var = _par(dss.Circuit.Losses())

print(f"Circuito: {dss.Circuit.Name()}")
print(f"Potência da subestação: {-p_kw:,.1f} kW | {-q_kvar:,.1f} kvar")
print(f"Perdas totais: {perdas_w / 1000:,.1f} kW ({perdas_w / 1000 / -p_kw:.2%} da potência)")

# 3) Tensões por nó
nos = dss.Circuit.AllNodeNames()
tensoes = dss.Circuit.AllBusMagPu()

df = pd.DataFrame({"no": nos, "v_pu": tensoes})
df["barra"] = df["no"].str.split(".").str[0]
df["fase"] = df["no"].str.split(".").str[1]
df["situacao"] = "ok"
df.loc[df["v_pu"] > V_MAX, "situacao"] = "acima de 1,05"
df.loc[df["v_pu"] < V_MIN, "situacao"] = "abaixo de 0,93"

df.to_csv(PASTA_RESULTADOS / "tensoes_caso_base.csv", index=False, sep=";", decimal=",")

print(f"\nTensão mínima: {df['v_pu'].min():.4f} pu  ({df.loc[df['v_pu'].idxmin(), 'no']})")
print(f"Tensão máxima: {df['v_pu'].max():.4f} pu  ({df.loc[df['v_pu'].idxmax(), 'no']})")

fora = df[df["situacao"] != "ok"]
if fora.empty:
    print("Todos os nós dentro da faixa 0,93 - 1,05 pu.")
else:
    print("\nNós fora da faixa adequada:")
    print(fora[["no", "v_pu", "situacao"]].to_string(index=False))

# 4) Gráfico do perfil de tensão por fase
cores = {"1": "tab:blue", "2": "tab:orange", "3": "tab:green"}
fig, ax = plt.subplots(figsize=(11, 5))
for fase, grupo in df.groupby("fase"):
    if fase not in cores:
        continue
    ax.scatter(grupo["barra"], grupo["v_pu"], label=f"Fase {fase}", color=cores[fase], s=40)

ax.axhline(V_MAX, color="red", linestyle="--", linewidth=1, label="Limites PRODIST")
ax.axhline(V_MIN, color="red", linestyle="--", linewidth=1)
ax.set_title("IEEE 13 barras - perfil de tensão (caso base)")
ax.set_xlabel("Barra")
ax.set_ylabel("Tensão (pu)")
ax.tick_params(axis="x", rotation=45)
ax.grid(alpha=0.3)
ax.legend()
fig.tight_layout()
fig.savefig(PASTA_RESULTADOS / "perfil_tensao_caso_base.png", dpi=150)
print(f"\nArquivos salvos em: {PASTA_RESULTADOS}")
plt.show()