"""Gera relatorios/06_data_drift.pdf (reusa helpers de gerar_pdf_extra via exec parcial)."""
import re
src = open("gerar_pdf_extra.py", encoding="utf-8").read()
exec(src.split("# ============================================================ 07 - ETL")[0])
d = "06_data_drift/"
def readme_blocks():
    out = []
    for l in open(d + "README.md", encoding="utf-8").read().splitlines()[1:]:
        l = l.strip()
        if not l or l.startswith("|") or l.startswith("```") or l.startswith("pip ") or l.startswith("python "): continue
        l = re.sub(r"`([^`]+)`", r"<font name='DVM'>\1</font>", l); l = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", l)
        if l.startswith("## "): out.append(Paragraph(l[3:], H2))
        else: out.append(P(l.lstrip("- ").replace("_", "_") if not l[0].isdigit() else l))
    return out
res = [["Variável", "Teste", "Estatística", "p-value", "Status"],
 ["temperature", "KS", "0,3788", "8,5e-63", "DRIFT"], ["humidity", "KS", "0,4820", "1,4e-105", "DRIFT"],
 ["wind_speed", "KS", "0,0300", "0,759", "Estável"], ["precipitation", "KS", "0,3560", "1,2e-56", "DRIFT"],
 ["sky_condition", "Qui-Quadrado", "736,68", "1,1e-160", "DRIFT"]]
build("06_data_drift.pdf", capa("Monitoramento e Pipeline de Alertas de Data Drift") + [
 Paragraph("Resolução - Tarefas 1, 2 e 3", H1),
 P("Projeto completo em <font name='DVM'>06_data_drift/</font> (src/, data/, reports/). Execução: <font name='DVM'>python src/generate_data.py</font> e <font name='DVM'>python src/detect_drift.py</font>."),
 Paragraph("Resultados da execução", H2), tabela(res, [3.5*cm, 3.5*cm, 3*cm, 3*cm, 3*cm]), Spacer(1, 8),
 Preformatted(open(d + "reports/saida_console.txt", encoding="utf-8").read(), C),
 Paragraph("Relatório interativo (drift_report.html)", H2), img(d + "reports/grafico_drift.png", 15),
 PageBreak(), Paragraph("Relatório executivo gerado (exec_summary.html)", H2), img(d + "reports/print_exec_summary.png", 15),
 Paragraph("Log de auditoria (data/drift_summary.json)", H2), Preformatted("\n".join(open(d + "data/drift_summary.json", encoding="utf-8").read().splitlines()[:28]) + "\n...", C),
 PageBreak(), Paragraph("Pipeline e parecer técnico (README)", H1)] + readme_blocks() +
 [PageBreak(), Paragraph("Código - src/generate_data.py", H2), code(d + "src/generate_data.py"),
  PageBreak(), Paragraph("Código - src/detect_drift.py", H2), code(d + "src/detect_drift.py"),
  PageBreak(), Paragraph("Código - src/report_generator.py", H2), code(d + "src/report_generator.py")])
print("ok")
