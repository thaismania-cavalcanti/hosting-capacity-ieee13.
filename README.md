# Capacidade de hospedagem de geração fotovoltaica no alimentador IEEE 13 barras

Estudo de **hosting capacity** de geração fotovoltaica (FV) no alimentador de teste IEEE 13 barras, com **OpenDSS** e **Python**. O estudo verifica quanta geração FV cada ponto da rede suporta sem violar os limites de tensão do **PRODIST Módulo 8** ou a capacidade térmica dos condutores, e como a geração altera as perdas técnicas do alimentador.

> **English summary:** PV hosting capacity study on the IEEE 13-node test feeder using OpenDSS (OpenDSSDirect.py). PV is increased in 100 kW steps at different buses until a voltage (1.05 pu) or thermal (100 % of conductor rating) violation occurs. Hosting capacity was 5.2 MW at bus 680 and 2.1 MW at bus 675, both limited by line loading rather than voltage, since the voltage regulators absorb the voltage rise until they reach their tap limits.

---

## Principais resultados

| | Barra 680 | Barra 675 |
|---|---|---|
| **Capacidade de hospedagem** | **5.200 kW** | **2.100 kW** |
| Critério que limita | Sobrecarga da linha 671–680 (aérea, 730 A) | Sobrecarga da linha 692–675 (subterrânea, 260 A) |
| Perdas mínimas | 50,8 kW com 2.400 kW de FV | 42,1 kW com 2.400 kW de FV |

Perdas do caso base, sem FV: **112,4 kW** (3,15 % da potência fornecida pela subestação).

### Conclusões

1. **O ponto de conexão muda o resultado.** A barra 675, embora mais próxima da subestação, suporta menos da metade da geração da barra 680, porque é alimentada por um cabo subterrâneo de menor capacidade.
2. **O limite foi térmico, e não de tensão.** Os reguladores de tensão reduzem o tap à medida que a geração eleva a tensão. Na barra 680, a tensão só ultrapassa 1,05 pu perto de 6,7 MW, depois que os reguladores esgotam a faixa de taps.
3. **As perdas seguem uma curva em "U".** A geração reduz as perdas até cerca de 2,4 MW, quando passa a abastecer as cargas próximas. Acima disso, o fluxo reverso aumenta as perdas, que na barra 680 voltam ao nível do caso base perto de 4,8 MW.
4. **Na barra 675, o ponto de menores perdas (2,4 MW) está acima do limite técnico (2,1 MW).** O cabo se esgota antes que a rede aproveite todo o benefício da geração.

---

## Gráficos

### Caso base: perfil de tensão sem geração
![Perfil de tensão do caso base](resultados/perfil_tensao_caso_base.png)

A tensão cai ao longo do alimentador até 0,96 pu na barra 611. A fase 2 opera mais alta que as demais (cerca de 1,04 pu) por ter menos carga, o que mostra o desequilíbrio do alimentador. Os nós RG60, na saída do regulador, ficam em 1,056 pu porque o regulador eleva a tensão de propósito para compensar a queda ao longo da linha.

### Capacidade de hospedagem: barra 680
![Hosting capacity na barra 680](resultados/hosting_capacity_680.png)

### Capacidade de hospedagem: barra 675
![Hosting capacity na barra 675](resultados/hosting_capacity_675.png)

### Perdas técnicas em função da geração
![Perdas na barra 680](resultados/perdas_680.png)

---

## Metodologia

1. **Modelo:** alimentador IEEE 13 barras (4,16 kV), com regulador de tensão monofásico por fase, transformador de distribuição 4,16/0,48 kV, bancos de capacitores e cargas desequilibradas.
2. **Capacidade dos condutores:** o modelo de referência não informa a corrente nominal das linhas, e nesse caso o OpenDSS adota 400 A para todas. Foram atribuídas capacidades aproximadas conforme os condutores especificados para o IEEE 13 (ex.: 730 A para o 556.500 ACSR do tronco e 260 A para o cabo subterrâneo de 250 kcmil).
3. **Caso base:** fluxo de potência sem geração, para obter o perfil de tensão, a potência fornecida e as perdas.
4. **Geração FV:** sistema trifásico com fator de potência unitário, irradiância máxima (pior caso para sobretensão) e inversor com 10 % de folga sobre a potência dos módulos.
5. **Varredura:** a potência FV é aumentada em passos de 100 kW. Em cada passo, o circuito é recompilado e o fluxo de potência é resolvido com os reguladores atuando.
6. **Critérios de violação:**
   - tensão acima de **1,05 pu** (faixa adequada do PRODIST Módulo 8 para média tensão) em qualquer nó de carga;
   - carregamento acima de **100 %** da corrente nominal em qualquer linha.
7. **Capacidade de hospedagem:** maior potência FV simulada sem nenhuma violação.

Os nós RG60 (saída do regulador) ficam fora do critério de tensão, porque são o ponto de controle do regulador e não um ponto de conexão de consumidores. A chave 671–692 fica fora do critério de carregamento.

---

## Limitações e próximos passos

- Análise estática (*snapshot*) no pior caso: irradiância máxima com carga nominal. **Próximo passo:** simulação de 24 h com curvas de carga e de geração.
- FV equilibrado entre as fases, com fator de potência unitário. **Próximo passo:** avaliar o controle **volt-var** do inversor como mitigação.
- Capacidades dos condutores aproximadas.
- Ainda não avaliados: carregamento do transformador de distribuição, fluxo reverso nos reguladores e proteção.

---

## Como reproduzir

```bash
pip install -r requirements.txt
python etapa2_caso_base.py           # caso base
python etapa3_hosting_capacity.py    # hosting capacity (barra definida em BARRA_FV)
```

Estrutura do repositório:

```
dados/IEEE13Nodeckt.dss        circuito IEEE 13 barras
etapa2_caso_base.py            fluxo de potência e perfil de tensão sem FV
etapa3_hosting_capacity.py     varredura de potência FV e capacidade de hospedagem
resultados/                    tabelas (CSV) e gráficos (PNG)
```

---

## Autora

**Thaismânia Cavalcanti**, engenheira eletricista, com pós-graduações em Sistemas Elétricos de Potência e em Proteção de Sistemas Elétricos de Potência.

[LinkedIn](https://www.linkedin.com/in/thaismania-cavalcanti)
