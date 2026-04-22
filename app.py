# =============================
# CONTROLE FINANCEIRO - VERSÃO FINAL
# =============================

from flask import Flask, render_template_string, request, redirect, send_file
import sqlite3
from datetime import datetime
from reportlab.platypus import SimpleDocTemplate, Paragraph
from reportlab.lib.styles import getSampleStyleSheet

app = Flask(__name__)

# =============================
# BANCO
# =============================

def conectar():
    return sqlite3.connect("database.db")

def criar_db():
    conn = conectar()
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS movimentacoes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tipo TEXT,
        valor REAL,
        descricao TEXT,
        categoria TEXT,
        data TEXT
    )
    """)

    conn.commit()
    conn.close()

criar_db()

# =============================
# HTML
# =============================

HTML = """
<!DOCTYPE html>
<html>
<head>
<title>Controle Financeiro</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<style>
body { font-family: Arial; background: #8A05BE; color: white; }
.container { max-width: 900px; margin: auto; padding: 20px; }
.card { background: white; color: black; padding: 20px; border-radius: 15px; margin-bottom: 20px; }
input, select { padding: 10px; margin: 5px; border-radius: 8px; }
button { padding: 10px; background: #8A05BE; color: white; border: none; border-radius: 8px; }
table { width: 100%; border-collapse: collapse; }
th, td { padding: 10px; border-bottom: 1px solid #ddd; text-align: center; }
.gasto { color: red; }
.entrada { color: green; }
</style>
</head>
<body>
<div class="container">
<h2>💰 Controle Financeiro</h2>

<div class="card">
<strong>Saldo:</strong> R$ {{ saldo }}<br>
Entradas: R$ {{ entradas }} | Gastos: R$ {{ gastos }}
</div>

<div class="card">
<form method="post" action="/add">
<select name="tipo">
<option value="entrada">Entrada</option>
<option value="gasto">Gasto</option>
</select>
<input type="number" step="0.01" name="valor" placeholder="Valor" required>
<input type="text" name="descricao" placeholder="Descrição" required>

<select name="categoria">
<option>Salário</option>
<option>Renda Extra</option>
<option>Moradia</option>
<option>Contas</option>
<option>Transporte</option>
<option>Educação</option>
<option>Saúde</option>
<option>Filhos</option>
<option>Mercado</option>
<option>Alimentação (fora/fds)</option>
<option>Compras</option>
<option>Lazer</option>
<option>Assinaturas</option>
<option>Outros</option>
</select>

<input type="date" name="data" value="{{ hoje }}" required>
<button>Adicionar</button>
</form>
</div>

<div class="card">
<form method="get">
<input type="date" name="inicio">
<input type="date" name="fim">
<select name="tipo">
<option value="">Todos</option>
<option value="entrada">Entradas</option>
<option value="gasto">Gastos</option>
</select>
<select name="categoria">
<option value="">Todas categorias</option>
<option>Moradia</option>
<option>Contas</option>
<option>Transporte</option>
<option>Educação</option>
<option>Saúde</option>
<option>Filhos</option>
<option>Mercado</option>
<option>Alimentação (fora/fds)</option>
<option>Compras</option>
<option>Lazer</option>
<option>Assinaturas</option>
</select>
<button>Filtrar</button>
</form>
<a href="/pdf">📄 Gerar PDF</a>
</div>

<div class="card">
<canvas id="grafico"></canvas>
</div>

<div class="card">
<table>
<tr>
<th>Data</th><th>Tipo</th><th>Descrição</th><th>Categoria</th><th>Valor</th><th>Ações</th>
</tr>
{% for m in dados %}
<tr>
<td>{{m[5]}}</td>
<td class="{{m[1]}}">{{m[1]}}</td>
<td>{{m[3]}}</td>
<td>{{m[4]}}</td>
<td>R$ {{m[2]}}</td>
<td>
<a href="/delete/{{m[0]}}">🗑️</a>
<a href="/edit/{{m[0]}}">✏️</a>
</td>
</tr>
{% endfor %}
</table>
</div>

</div>

<script>
const ctx = document.getElementById('grafico');
new Chart(ctx, {
    type: 'doughnut',
    data: {
        labels: {{ categorias|safe }},
        datasets: [{ data: {{ valores|safe }} }]
    }
});
</script>

</body>
</html>
"""

# =============================
# ROTAS
# =============================

@app.route("/")
def index():
    inicio = request.args.get("inicio")
    fim = request.args.get("fim")
    tipo = request.args.get("tipo")
    categoria = request.args.get("categoria")

    conn = conectar()
    cursor = conn.cursor()

    query = "SELECT * FROM movimentacoes WHERE 1=1"
    params = []

    if inicio and fim:
        query += " AND data BETWEEN ? AND ?"
        params += [inicio, fim]

    if tipo:
        query += " AND tipo=?"
        params.append(tipo)

    if categoria:
        query += " AND categoria=?"
        params.append(categoria)

    query += " ORDER BY data DESC"

    cursor.execute(query, params)
    dados = cursor.fetchall()

    cursor.execute("SELECT SUM(valor) FROM movimentacoes WHERE tipo='entrada'")
    entradas = cursor.fetchone()[0] or 0

    cursor.execute("SELECT SUM(valor) FROM movimentacoes WHERE tipo='gasto'")
    gastos = cursor.fetchone()[0] or 0

    saldo = entradas - gastos

    cursor.execute("SELECT categoria, SUM(valor) FROM movimentacoes WHERE tipo='gasto' GROUP BY categoria")
    graf = cursor.fetchall()
    categorias = [g[0] for g in graf]
    valores = [g[1] for g in graf]

    hoje = datetime.now().strftime("%Y-%m-%d")

    conn.close()

    return render_template_string(HTML, dados=dados, saldo=round(saldo,2), entradas=round(entradas,2), gastos=round(gastos,2), categorias=categorias, valores=valores, hoje=hoje)

@app.route("/add", methods=["POST"])
def add():
    conn = conectar()
    cursor = conn.cursor()

    cursor.execute("INSERT INTO movimentacoes (tipo, valor, descricao, categoria, data) VALUES (?,?,?,?,?)",
                   (request.form['tipo'], request.form['valor'], request.form['descricao'], request.form['categoria'], request.form['data']))

    conn.commit()
    conn.close()
    return redirect("/")

@app.route("/delete/<int:id>")
def delete(id):
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM movimentacoes WHERE id=?", (id,))
    conn.commit()
    conn.close()
    return redirect("/")

@app.route("/edit/<int:id>", methods=["GET","POST"])
def edit(id):
    conn = conectar()
    cursor = conn.cursor()

    if request.method == "POST":
        cursor.execute("UPDATE movimentacoes SET tipo=?, valor=?, descricao=?, categoria=?, data=? WHERE id=?",
                       (request.form['tipo'], request.form['valor'], request.form['descricao'], request.form['categoria'], request.form['data'], id))
        conn.commit()
        conn.close()
        return redirect("/")

    cursor.execute("SELECT * FROM movimentacoes WHERE id=?", (id,))
    m = cursor.fetchone()
    conn.close()

    return f"""
    <form method='post'>
    Tipo:<input name='tipo' value='{m[1]}'><br>
    Valor:<input name='valor' value='{m[2]}'><br>
    Desc:<input name='descricao' value='{m[3]}'><br>
    Cat:<input name='categoria' value='{m[4]}'><br>
    Data:<input name='data' value='{m[5]}'><br>
    <button>Salvar</button>
    </form>
    """

@app.route("/pdf")
def gerar_pdf():
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM movimentacoes")
    dados = cursor.fetchall()
    conn.close()

    doc = SimpleDocTemplate("relatorio.pdf")
    styles = getSampleStyleSheet()
    elementos = []

    for d in dados:
        texto = f"{d[5]} - {d[1]} - R$ {d[2]} - {d[3]}"
        elementos.append(Paragraph(texto, styles['Normal']))

    doc.build(elementos)

    return send_file("relatorio.pdf", as_attachment=True)

# =============================
# RUN
# =============================

if __name__ == "__main__":
    app.run(debug=True)
