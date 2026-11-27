"""Tarefa 3 - Gera automaticamente data/drift_summary.json e reports/exec_summary.html + .md
a partir das estatísticas calculadas em tempo de execução (nada é digitado à mão)."""
import json
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
LIMITE_DRIFT_RETREINO = 0.30     # retreina se >= 30% das colunas tiverem drift
LIMITE_NULOS = 0.02              # alerta de Data Quality se > 2% de NaN

def consolidar(res, alpha):
    n = len(res); com_drift = [c for c, v in res.items() if v["drift"]]
    pct = len(com_drift) / n
    dq = {c: v["nulos_producao"] for c, v in res.items() if v["nulos_producao"] > LIMITE_NULOS}
    retreinar = pct >= LIMITE_DRIFT_RETREINO
    return {
        "timestamp_execucao": datetime.now().isoformat(timespec="seconds"),
        "alpha": alpha,
        "total_variaveis_analisadas": n,
        "variaveis_com_drift": com_drift,
        "percentual_colunas_com_drift": round(100 * pct, 1),
        "alertas_data_quality": {c: round(100 * p, 2) for c, p in dq.items()},
        "decisao_retreinamento": "ACIONAR RETREINAMENTO" if retreinar else "MANTER MODELO",
        "acionar_retreinamento": retreinar,
        "metricas_por_coluna": res,
    }

def para_markdown(s):
    L = ["# Relatório Executivo de Data Drift", f"_Gerado em {s['timestamp_execucao']}_", "",
         f"- Variáveis analisadas: **{s['total_variaveis_analisadas']}**",
         f"- Colunas com drift: **{s['percentual_colunas_com_drift']}%** ({', '.join(s['variaveis_com_drift']) or 'nenhuma'})",
         f"- Decisão: **{s['decisao_retreinamento']}**", "",
         "| Variável | Teste | Estatística | p-value | % NaN (prod) | Status |", "|---|---|---|---|---|---|"]
    for c, v in s["metricas_por_coluna"].items():
        st = "🚨 DRIFT" if v["drift"] else "✅ Estável"
        L.append(f"| {c} | {v['teste']} | {v['estatistica']:.4f} | {v['p_value']:.2e} | {100*v['nulos_producao']:.1f}% | {st} |")
    L += ["", "## Data Quality"]
    L += [f"- ⚠️ `{c}`: {p}% de valores ausentes em produção" for c, p in s["alertas_data_quality"].items()] or ["- Nenhum alerta."]
    L += ["", "## Diagnóstico final", diagnostico(s)]
    return "\n".join(L)

def diagnostico(s):
    if s["acionar_retreinamento"]:
        return (f"Saúde dos dados: **CRÍTICA**. {s['percentual_colunas_com_drift']}% das colunas apresentam drift significativo "
                f"(alpha={s['alpha']}). Recomenda-se retreinar o modelo com dados recentes e corrigir os problemas de qualidade apontados.")
    return "Saúde dos dados: **OK**. Mantenha o monitoramento."

def para_html(s):
    linhas = ""
    for c, v in s["metricas_por_coluna"].items():
        cor = "#fde2e2" if v["drift"] else "#e3f6e8"
        st = "🚨 DRIFT" if v["drift"] else "✅ Estável"
        linhas += (f"<tr style='background:{cor}'><td>{c}</td><td>{v['teste']}</td><td>{v['estatistica']:.4f}</td>"
                   f"<td>{v['p_value']:.2e}</td><td>{100*v['nulos_producao']:.1f}%</td><td><b>{st}</b></td></tr>")
    dq = "".join(f"<li>⚠️ <code>{c}</code>: {p}% de NaN em produção</li>" for c, p in s["alertas_data_quality"].items()) or "<li>Nenhum alerta.</li>"
    cor = "#c62828" if s["acionar_retreinamento"] else "#2e7d32"
    return f"""<!doctype html><html lang="pt-br"><meta charset="utf-8"><title>Relatório Executivo de Drift</title>
<style>body{{font-family:Arial;max-width:900px;margin:30px auto}}table{{border-collapse:collapse;width:100%}}
td,th{{border:1px solid #ccc;padding:7px}}th{{background:#1a365d;color:#fff}}.dec{{padding:12px;color:#fff;background:{cor};font-size:18px}}</style>
<h1>Relatório Executivo de Data Drift</h1><p>Gerado em {s['timestamp_execucao']} | Variáveis: {s['total_variaveis_analisadas']} | Colunas com drift: {s['percentual_colunas_com_drift']}%</p>
<div class="dec">Decisão: {s['decisao_retreinamento']}</div><h2>Status por variável</h2>
<table><tr><th>Variável</th><th>Teste</th><th>Estatística</th><th>p-value</th><th>% NaN (prod)</th><th>Status</th></tr>{linhas}</table>
<h2>Data Quality</h2><ul>{dq}</ul><h2>Diagnóstico final</h2><p>{diagnostico(s).replace('**','')}</p></html>"""

def gerar_relatorios(res, alpha=0.05):
    s = consolidar(res, alpha)
    (BASE / "data").mkdir(exist_ok=True); (BASE / "reports").mkdir(exist_ok=True)
    (BASE / "data" / "drift_summary.json").write_text(json.dumps(s, indent=2, ensure_ascii=False), encoding="utf-8")
    (BASE / "reports" / "exec_summary.md").write_text(para_markdown(s), encoding="utf-8")
    (BASE / "reports" / "exec_summary.html").write_text(para_html(s), encoding="utf-8")
    print(f"\nDecisão: {s['decisao_retreinamento']} | drift em {s['percentual_colunas_com_drift']}% das colunas | alertas DQ: {s['alertas_data_quality']}")
    return s
