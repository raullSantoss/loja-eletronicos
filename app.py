from flask import Flask, render_template, request, redirect, url_for, session
import psycopg2

app = Flask(__name__)
app.secret_key = 'change_this_to_a_random_secret'

def get_username_from_email(email):
    """Extract username part from email (everything before @)"""
    return email.split('@')[0] if email else ''

def get_connection():
    return psycopg2.connect(
        host="localhost",
        dbname="saep_db",
        user="postgres",
        password="1234"
    )

@app.route("/")
def root():
    return redirect(url_for('login'))

@app.route("/home")
def index():
    # require login
    if not session.get('user_email'):
        return redirect(url_for('login'))
    # support optional search via ?q=term
    q = request.args.get('q', '').strip()
    conn = get_connection()
    cur = conn.cursor()
    # select explicit columns so template unpacking matches exactly 4 values
    try:
        if q:
            like = '%%' + q + '%%'
            cur.execute("SELECT id, nome, imagem, descricao FROM eletronicos WHERE nome ILIKE %s OR descricao ILIKE %s ORDER BY id", (like, like))
        else:
            cur.execute("SELECT id, nome, imagem, descricao FROM eletronicos ORDER BY id")
        eletronicos = cur.fetchall() #buscar todos os dados
    finally:
        cur.close() #desconecta o cursor
        conn.close() #desconecta do banco de dados

    username = get_username_from_email(session.get('user_email'))
    return render_template("index.html", eletronicos=eletronicos, username=username, q=q)

@app.route("/detalhes/<int:eletronico_id>")
def detalhes(eletronico_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM eletronicos WHERE id = %s", (eletronico_id,))
    eletronico = cur.fetchone() #buscar todos os dados
    cur.close() #desconecta o cursor
    conn.close() #desconecta do banco de dados

    return render_template("detalhes.html", eletronico=eletronico)


@app.route('/login', methods=['GET','POST'])
def login():
    error = None
    email_val = ''
    if request.method == 'POST':
        email = request.form.get('email','').strip()
        senha = request.form.get('senha','')
        email_val = email
        conn = get_connection()
        cur = conn.cursor()
        try:
            cur.execute("SELECT senha FROM usuario WHERE email = %s", (email,))
            row = cur.fetchone()
            if row and row[0] == senha:
                # successful login
                session['user_email'] = email
                cur.close()
                conn.close()
                return redirect(url_for('index'))
            else:
                error = 'E-mail ou senha inválidos.'
        except Exception as e:
            error = 'Erro ao verificar credenciais.'
        finally:
            try:
                cur.close()
                conn.close()
            except Exception:
                pass
    return render_template('login.html', error=error, email=email_val)


@app.route("/admin")
def admin():
    # require login
    if not session.get('user_email'):
        return redirect(url_for('login'))
    conn = get_connection()
    cur = conn.cursor()
    try:
        # buscar informações de entrada e saida da tabela estoque (se existir)
        cur.execute("""
            SELECT e.id, e.nome, e.imagem, e.descricao,
                   COALESCE(SUM(es.qtde_entrada),0) AS total_entrada,
                   COALESCE(SUM(es.qtde_saida),0) AS total_saida
            FROM eletronicos e
            LEFT JOIN estoque es ON es.eletronico_id = e.id
            GROUP BY e.id, e.nome, e.imagem, e.descricao
            ORDER BY e.nome ASC
        """)
        eletronicos = cur.fetchall()
    except Exception:
        # Se a tabela 'estoque' não existir, voltar para a consulta simples e preencher zeros
        conn.rollback()
        cur.execute("SELECT id, nome, imagem, descricao FROM eletronicos ORDER BY nome ASC")
        rows = cur.fetchall()
        # converter para formato (id, nome, imagem, descricao, entrada, saida)
        eletronicos = [(r[0], r[1], r[2], r[3], 0, 0) for r in rows]
    finally:
        cur.close()
        conn.close()

    username = get_username_from_email(session.get('user_email'))
    return render_template("admin.html", eletronicos=eletronicos, username=username)




@app.route('/admin/estoque')
def estoque_all():
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("""
            SELECT s.id, s.eletronico_id, e.nome, s.qtde_entrada, s.qtde_saida, s.data
            FROM estoque s
            LEFT JOIN eletronicos e ON e.id = s.eletronico_id
            ORDER BY s.data DESC NULLS LAST, s.id DESC
        """)
        movimentos = cur.fetchall()
    except Exception:
        conn.rollback()
        movimentos = []
    finally:
        cur.close()
        conn.close()

    return render_template('estoque.html', movimentos=movimentos, titulo='Movimentos de Estoque')


@app.route('/admin/estoque/<int:eletronico_id>')
def estoque_eletronico(eletronico_id):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("""
            SELECT s.id, s.qtde_entrada, s.qtde_saida, s.data
            FROM estoque s
            WHERE s.eletronico_id = %s
            ORDER BY s.data DESC NULLS LAST, s.id DESC
        """, (eletronico_id,))
        movimentos = cur.fetchall()
        # fetch product name
        cur.execute("SELECT nome FROM eletronicos WHERE id = %s", (eletronico_id,))
        prod = cur.fetchone()
        produto_nome = prod[0] if prod else ('#%s' % eletronico_id)
    except Exception:
        conn.rollback()
        movimentos = []
        produto_nome = ('#%s' % eletronico_id)
    finally:
        cur.close()
        conn.close()

    return render_template('estoque.html', movimentos=movimentos, titulo='Movimentos - ' + produto_nome)


@app.route('/admin/remover/<int:eletronico_id>', methods=['GET','POST'])
def remover(eletronico_id):
    conn = get_connection()
    cur = conn.cursor()
    produto_nome = None
    estoque_atual = 0
    error = None
    try:
        cur.execute("SELECT nome FROM eletronicos WHERE id = %s", (eletronico_id,))
        prod = cur.fetchone()
        produto_nome = prod[0] if prod else ('#%s' % eletronico_id)
        cur.execute("SELECT COALESCE(SUM(qtde_entrada),0) - COALESCE(SUM(qtde_saida),0) FROM estoque WHERE eletronico_id = %s", (eletronico_id,))
        estoque_atual = cur.fetchone()[0] or 0
    except Exception:
        conn.rollback()
    
    if request.method == 'POST':
        try:
            qty = int(request.form.get('qty', '0'))
        except Exception:
            qty = 0
        if qty <= 0:
            error = 'Informe uma quantidade válida (maior que zero).'
        else:
            # cap removal to current stock (you can change this behavior if you prefer allowing negative stock)
            if qty > estoque_atual:
                qty = estoque_atual
            if qty > 0:
                try:
                    cur.execute("INSERT INTO estoque (eletronico_id, qtde_entrada, qtde_saida) VALUES (%s, 0, %s)", (eletronico_id, qty))
                    conn.commit()
                except Exception:
                    conn.rollback()
                cur.close()
                conn.close()
                return redirect(url_for('admin'))
            else:
                error = 'Quantidade informada é maior que o estoque disponível.'

    cur.close()
    conn.close()
    return render_template('remover.html', produto_nome=produto_nome, estoque_atual=estoque_atual, error=error)


@app.route('/admin/gerenciar/<int:eletronico_id>', methods=['GET','POST'])
def gerenciar(eletronico_id):
    conn = get_connection()
    cur = conn.cursor()
    produto_nome = None
    estoque_atual = 0
    error = None
    try:
        cur.execute("SELECT nome FROM eletronicos WHERE id = %s", (eletronico_id,))
        prod = cur.fetchone()
        produto_nome = prod[0] if prod else ('#%s' % eletronico_id)
        cur.execute("SELECT COALESCE(SUM(qtde_entrada),0) - COALESCE(SUM(qtde_saida),0) FROM estoque WHERE eletronico_id = %s", (eletronico_id,))
        estoque_atual = cur.fetchone()[0] or 0
    except Exception:
        conn.rollback()

    if request.method == 'POST':
        action = request.form.get('action', 'remove')
        try:
            qty = int(request.form.get('qty', '0'))
        except Exception:
            qty = 0
        if qty <= 0:
            error = 'Informe uma quantidade válida (maior que zero).'
        else:
            if action == 'add':
                try:
                    cur.execute("INSERT INTO estoque (eletronico_id, qtde_entrada, qtde_saida) VALUES (%s, %s, 0)", (eletronico_id, qty))
                    conn.commit()
                except Exception:
                    conn.rollback()
                cur.close()
                conn.close()
                return redirect(url_for('admin'))
            else:
                # removal: cap to current stock
                if qty > estoque_atual:
                    qty = estoque_atual
                if qty > 0:
                    try:
                        cur.execute("INSERT INTO estoque (eletronico_id, qtde_entrada, qtde_saida) VALUES (%s, 0, %s)", (eletronico_id, qty))
                        conn.commit()
                    except Exception:
                        conn.rollback()
                    cur.close()
                    conn.close()
                    return redirect(url_for('admin'))
                else:
                    error = 'Quantidade informada é maior que o estoque disponível.'

    cur.close()
    conn.close()
    return render_template('gerenciar.html', produto_nome=produto_nome, estoque_atual=estoque_atual, error=error)

@app.route("/admin/novo", methods=["GET", "POST"])
def novo():
    if request.method == "POST":
        nome = request.form["nome"]
        descricao = request.form["descricao"]
        imagem = request.form["imagem"]

        conn = get_connection()
        cur = conn.cursor()
        cur.execute("INSERT INTO eletronicos (nome, descricao, imagem) VALUES (%s, %s, %s)",
                    (nome, descricao, imagem))
        conn.commit()
        cur.close()
        conn.close()

        return redirect(url_for("admin"))

    return render_template("form.html", titulo="Novo Eletrônico")

@app.route("/admin/editar/<int:eletronico_id>", methods=["GET", "POST"])
def editar(eletronico_id):

    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM eletronicos WHERE id = %s", (eletronico_id,))
    eletronico = cur.fetchone()
    cur.close()
    conn.close()

    if request.method == "POST":
        nome = request.form["nome"]
        descricao = request.form["descricao"]
        imagem = request.form["imagem"]

        conn = get_connection()
        cur = conn.cursor()
        cur.execute("UPDATE eletronicos SET nome = %s, descricao = %s, imagem = %s WHERE id = %s",
                    (nome, descricao, imagem, eletronico_id))
        conn.commit()
        cur.close()
        conn.close()

        return redirect(url_for("admin"))

    return render_template("form.html", titulo="Editar Eletrônico", eletronico=eletronico)

@app.route("/admin/excluir/<int:eletronico_id>")
def excluir(eletronico_id):
    conn = get_connection()
    cur = conn.cursor()
    try:
        # Primeiro deleta os registros de estoque relacionados
        cur.execute("DELETE FROM estoque WHERE eletronico_id = %s", (eletronico_id,))
        # Depois deleta o eletrônico
        cur.execute("DELETE FROM eletronicos WHERE id = %s", (eletronico_id,))
        conn.commit()
    except Exception as e:
        conn.rollback()
    finally:
        cur.close()
        conn.close()
    return redirect(url_for("admin"))



if __name__ == "__main__":
    app.run(debug=True)
