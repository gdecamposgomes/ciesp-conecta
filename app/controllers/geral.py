import os
import re
from flask import Blueprint, render_template, request, redirect, url_for, flash, session, current_app, jsonify, send_from_directory
from ..models.classes import *
from ..models.database import Database
from ..utils import *
from ..notificacoes import (
    garantir_tabela_notificacoes,
    criar_notificacao
)


geral_bp = Blueprint('geral', __name__)
db = Database()


def separar_categorias(categorias):
    """
    Separa as categorias armazenadas no banco de dados
    em uma lista para apresentação na tela.
    """

    if not categorias:
        return []

    return [
        categoria.strip()
        for categoria in str(categorias).split(",")
        if categoria.strip()
    ]


def registrar_notificacao_segura(**dados):
    """
    Registra uma notificação sem interromper a ação principal
    caso ocorra algum erro no sistema de notificações.
    """

    try:
        criar_notificacao(**dados)
    except Exception:
        current_app.logger.exception(
            "Erro ao registrar notificação."
        )


@geral_bp.route("/", methods=["GET", "POST"])
def index():

    if request.method == "GET":

        if session.get("id_usuario"):

            if session.get("admin"):
                return redirect(url_for('admin.painel'))
            else:
                return redirect(url_for('geral.explorar'))

        return render_template("login.html")

    session.clear()

    login = request.form.get("cnpj", "").strip()
    senha = request.form.get("senha", "").strip()

    # LOGIN DE ADMINISTRADOR

    if login.upper() == "CIESPCONECTA":

        for admin in db.execute_query("SELECT * FROM admins"):

            if not senha_confere(admin["senha"], senha):
                continue

            session.permanent = True
            session["id_usuario"] = admin["id"]
            session["nome"] = admin["nome"].split()[0]
            session["admin"] = 1

            permissoes = [
                "gerenciar_empresas",
                "registrar_associacoes",
                "ver_estatisticas_gerais",
                "ver_relatorios",
                "publicar_eventos",
                "gerenciar_eventos"
            ]

            for permissao in permissoes:
                if admin[permissao]:
                    session[permissao] = 1

            if admin["status"] == "Inativo":
                db.execute_non_query(
                    "UPDATE admins SET status = 'Ativo' WHERE id = ?",
                    admin["id"]
                )

                flash(
                    f"Conta reativada com sucesso. Bem-vindo de volta, {session['nome']}!",
                    "sucesso"
                )
            else:
                flash(
                    f"Bem-vindo de volta, {session['nome']}!",
                    "sucesso"
                )

            return redirect(url_for("admin.painel"))

    # LOGIN DE USUÁRIO DE EMPRESA

    else:

        cnpj_informado = normalizar_cnpj(login)

        # Uma empresa pode ter vários usuários: confere a senha de todos
        # os usuários daquele CNPJ, não só a do primeiro cadastrado.
        usuarios = [
            usuario for usuario in db.execute_query("SELECT * FROM usuarios")
            if normalizar_cnpj(usuario["cnpj"]) == cnpj_informado
        ]

        for usuario in usuarios:

            if not senha_confere(usuario["senha"], senha):
                continue

            empresa = db.execute_query(
                "SELECT nome_fantasia, associada FROM empresas WHERE id = ?",
                usuario["id_empresa"]
            )

            if not empresa:
                flash("Empresa vinculada não encontrada.", "erro")
                return redirect(url_for("geral.index"))

            session.permanent = True
            session["id_usuario"] = usuario["id"]
            session["id_empresa"] = usuario["id_empresa"]
            session["nome"] = usuario["nome"].split()[0]
            session["nome_fantasia"] = empresa[0]["nome_fantasia"]
            session["cnpj"] = usuario["cnpj"]

            permissoes = [
                "adicionar_usuarios",
                "gerenciar_usuarios",
                "editar_perfil",
                "ver_dados_estatisticos",
                "ver_relatorios",
                "adicionar_produtos_servicos",
                "gerenciar_produtos_servicos",
                "fazer_conexoes",
                "fechar_parcerias"
            ]

            for permissao in permissoes:
                if usuario[permissao]:
                    session[permissao] = 1

            if usuario["status"] == "Inativo":
                db.execute_non_query(
                    "UPDATE usuarios SET status = 'Ativo' WHERE id = ?",
                    usuario["id"]
                )

                flash(
                    f"Conta reativada com sucesso. Bem-vindo de volta, {session['nome']}!",
                    "sucesso"
                )
            else:
                flash(
                    f"Bem-vindo de volta, {session['nome']}!",
                    "sucesso"
                )

            return redirect(url_for("geral.explorar"))

    flash("CNPJ e/ou senha incorretos.", "erro")
    return redirect(url_for("geral.index"))


@geral_bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("geral.index"))


@geral_bp.route("/eventos", methods=["GET"])
@verificar_login()
def eventos():

    eventos = []
    dados = db.execute_query("SELECT * FROM eventos ORDER BY id DESC")

    if dados:
        lista = dados if isinstance(dados, list) else [dados]

        for i in lista:
            post = {
                'id': i['id'],
                'nome': i['titulo'],
                'texto': i['texto']
            }

            eventos.append(post)

    return render_template("eventos.html", eventos=eventos)


@geral_bp.route("/empresa/<int:id>", methods=["GET"])
@verificar_login()
@verificar_tipo("empresa")
def empresa(id):

    garantir_colunas_produtos(db)

    if id == int(session["id_empresa"]):
        return redirect(url_for("empresa.perfil"))

    empresa = db.execute_query(
        "SELECT * FROM empresas WHERE id = ? AND status = 'Ativo'",
        id
    )

    if not empresa:
        flash("Empresa não encontrada.", "erro")
        return redirect(url_for("geral.explorar"))

    empresa = dict(empresa[0])

    # Separa as categorias para exibição em tags.

    empresa["categorias_lista"] = separar_categorias(
        empresa.get("categorias")
    )

    # A conexão já foi registrada na rota POST.
    # Nesse caso, não registra uma visualização duplicada.

    if request.args.get("conectado") != "1":

        registrar_interacao(id_empresa=id)

        registrar_notificacao_segura(
            id_empresa=id,
            id_empresa_origem=session.get("id_empresa"),
            id_usuario_origem=session.get("id_usuario"),
            tipo="acesso_perfil",
            titulo="Visita ao perfil",
            mensagem=(
                f"{session.get('nome_fantasia', 'Uma empresa')} "
                "visitou o perfil da sua empresa."
            ),
            link=url_for("geral.explorar")
        )

    dado = db.execute_query("""
        SELECT id, id_empresa, nome, descricao, categoria, preco,
            unidade_medida, estoque, imagem
        FROM produtos_servicos
        WHERE id_empresa = ? AND status = 'Ativo'
        ORDER BY id DESC
    """, id)

    produtos = [dict(item) for item in dado] if dado else []

    return render_template(
        "explorar.html",
        modo="perfil",
        empresa=empresa,
        produtos=produtos,
        pesquisa="",
        tipo="todos"
    )


@geral_bp.route("/produto-servico/<int:id>", methods=["GET"])
@verificar_login()
@verificar_tipo("empresa")
def produto_servico(id):

    garantir_colunas_produtos(db)

    dado = db.execute_query("""
        SELECT p.id, p.id_empresa, p.nome, p.descricao, p.categoria,
            p.preco, p.unidade_medida, p.status, p.imagem,
            e.nome_fantasia, e.razao_social, e.cnpj
        FROM produtos_servicos p
        INNER JOIN empresas e ON e.id = p.id_empresa
        WHERE p.id = ? AND p.status = 'Ativo' AND e.status = 'Ativo'
    """, id)

    if not dado:
        flash("Produto ou serviço não encontrado.", "erro")
        return redirect(url_for("geral.explorar"))

    produto = dict(dado[0])

    if int(produto["id_empresa"]) == int(session["id_empresa"]):
        flash("Este produto pertence à sua empresa.", "erro")
        return redirect(url_for("empresa.meus_produtos_servicos"))

    registrar_interacao(
        id_empresa=produto["id_empresa"],
        id_produto=produto["id"]
    )

    registrar_notificacao_segura(
        id_empresa=produto["id_empresa"],
        id_empresa_origem=session.get("id_empresa"),
        id_usuario_origem=session.get("id_usuario"),
        tipo="acesso_produto",
        titulo="Visualização de produto ou serviço",
        mensagem=(
            f"{session.get('nome_fantasia', 'Uma empresa')} "
            f"visualizou o item '{produto['nome']}'."
        ),
        link=url_for("geral.explorar")
    )

    return render_template(
        "explorar.html",
        modo="produto",
        produto=produto,
        pesquisa="",
        tipo="todos"
    )


@geral_bp.route("/imagem-empresa/<int:id>")
def imagem_empresa(id):

    pasta = os.path.join(
        current_app.config["UPLOAD_FOLDER"],
        "empresas"
    )

    arquivo = f"empresa-{id}.png"
    caminho = os.path.join(pasta, arquivo)

    if os.path.isfile(caminho):
        return send_from_directory(pasta, arquivo)

    return redirect(url_for("geral.icone", nome="usuario-padrao"))


@geral_bp.route("/imagem-produto-servico/<int:id>")
def imagem_produto_servico(id):

    garantir_colunas_produtos(db)

    pasta = pasta_imagens_produtos()

    # Verifica primeiro o padrão atual de nomes.

    arquivo = f"produto-servico-{id}.png"

    if os.path.isfile(os.path.join(pasta, arquivo)):
        return send_from_directory(pasta, arquivo)

    # Verifica o nome registrado no banco.

    produto = db.execute_query(
        "SELECT imagem FROM produtos_servicos WHERE id = ?",
        id
    )

    if produto and produto[0]["imagem"]:

        arquivo = os.path.basename(produto[0]["imagem"])

        if os.path.isfile(os.path.join(pasta, arquivo)):
            return send_from_directory(pasta, arquivo)

    # Mantém compatibilidade com imagens salvas pelo padrão antigo.

    arquivo = f"produtos-servicos-{id}.png"

    if os.path.isfile(os.path.join(pasta, arquivo)):
        return send_from_directory(pasta, arquivo)

    return redirect(url_for("geral.icone", nome="imagem_vazia"))


@geral_bp.route("/icone")
def icone():

    nome = request.args.get("nome", "").strip().lower()

    if not nome:
        return "Nome não informado", 400

    # Aceita "olho-aberto", "olho_aberto" e "icone_olho_aberto" para o mesmo ícone.
    nome = nome.replace("_", "-").replace(" ", "-")

    if nome.startswith("icone-"):
        nome = nome[len("icone-"):]

    if not re.fullmatch(r"[a-z0-9-]+", nome):
        return "Nome inválido", 400

    diretorio = os.path.join(
        current_app.root_path,
        "static",
        "img",
        "icons"
    )

    arquivo = f"icone-{nome}.svg"

    if not os.path.isfile(os.path.join(diretorio, arquivo)):

        # Nunca devolve imagem quebrada: usa um ícone neutro no lugar.
        current_app.logger.warning("Ícone inexistente solicitado: %s", nome)

        arquivo = "icone-imagem-vazia.svg"

    resposta = send_from_directory(
        diretorio,
        arquivo,
        mimetype="image/svg+xml"
    )

    resposta.headers["Cache-Control"] = "public, max-age=86400"

    return resposta


@geral_bp.route("/atualizar-tema-auto", methods=["POST"])
def atualizar_tema_auto():

    if not session.get("tema_alterado"):

        tema = request.form.get("tema_navegador")

        if tema not in ("dark", "light"):
            return "", 400

        session["tema"] = tema

    return "", 204


@geral_bp.route("/atualizar-tema-manual", methods=["POST"])
def atualizar_tema_manual():

    tema = request.form.get("tema_navegador")

    if tema not in ("dark", "light"):
        return "", 400

    session["tema"] = tema
    session["tema_alterado"] = True

    return "", 204


@geral_bp.route("/service-worker")
def service_worker():

    response = send_from_directory(
        current_app.static_folder,
        "sw.js"
    )

    response.headers["Content-Type"] = "application/javascript"
    response.headers["Service-Worker-Allowed"] = "/"

    return response


@geral_bp.route("/manifest")
def manifest():

    return send_from_directory(
        current_app.static_folder,
        "manifest.json",
        mimetype="application/manifest+json"
    )


@geral_bp.route("/explorar", methods=["GET"])
@verificar_login()
@verificar_tipo("empresa")
def explorar():

    garantir_colunas_produtos(db)

    pesquisa = request.args.get("q", "").strip()
    tipo = request.args.get("tipo", "todos").strip().lower()

    if tipo not in ("todos", "empresas", "produtos"):
        tipo = "todos"

    empresas = []
    produtos = []
    termo = f"%{pesquisa}%"

    if tipo in ("todos", "empresas"):

        dado = db.execute_query("""
            SELECT id, nome_fantasia, razao_social, categorias, nome_drmd
            FROM empresas
            WHERE id != ? AND status = 'Ativo'
            AND (? = '' OR nome_fantasia LIKE ? OR razao_social LIKE ?
                OR categorias LIKE ? OR nome_drmd LIKE ?)
            ORDER BY nome_fantasia ASC
            LIMIT 50
        """,
            session["id_empresa"],
            pesquisa,
            termo,
            termo,
            termo,
            termo
        )

        empresas = [dict(item) for item in dado] if dado else []

        # Separa as categorias de cada empresa em uma lista.

        for empresa_item in empresas:
            empresa_item["categorias_lista"] = separar_categorias(
                empresa_item.get("categorias")
            )

    if tipo in ("todos", "produtos"):

        dado = db.execute_query("""
            SELECT p.id, p.id_empresa, p.nome, p.descricao, p.categoria,
                p.preco, p.unidade_medida, p.status, p.imagem, e.nome_fantasia
            FROM produtos_servicos p
            INNER JOIN empresas e ON e.id = p.id_empresa
            WHERE p.id_empresa != ? AND p.status = 'Ativo' AND e.status = 'Ativo'
            AND (? = '' OR p.nome LIKE ? OR p.descricao LIKE ?
                OR p.categoria LIKE ? OR p.tags LIKE ? OR e.nome_fantasia LIKE ?)
            ORDER BY p.id DESC
            LIMIT 50
        """,
            session["id_empresa"],
            pesquisa,
            termo,
            termo,
            termo,
            termo,
            termo
        )

        produtos = [dict(item) for item in dado] if dado else []

    return render_template(
        "explorar.html",
        pesquisa=pesquisa,
        tipo=tipo,
        empresas=empresas,
        produtos=produtos,
        modo="pesquisa"
    )


@geral_bp.route("/conectar-empresa/<int:id>", methods=["POST"])
@verificar_login()
@verificar_tipo("empresa")
def conectar_empresa(id):

    if not session.get("fazer_conexoes"):

        flash(
            "Você não tem permissão para realizar conexões.",
            "erro"
        )

        return redirect(url_for("geral.explorar"))

    if id == int(session["id_empresa"]):

        flash(
            "Você não pode realizar uma conexão com sua própria empresa.",
            "erro"
        )

        return redirect(url_for("geral.explorar"))

    empresa = db.execute_query(
        "SELECT * FROM empresas WHERE id = ? AND status = 'Ativo'",
        id
    )

    if not empresa:
        flash("Empresa não encontrada.", "erro")
        return redirect(url_for("geral.explorar"))

    empresa = dict(empresa[0])

    try:

        registrado = registrar_interacao(id_empresa=id)

        if registrado:

            registrar_notificacao_segura(
                id_empresa=id,
                id_empresa_origem=session.get("id_empresa"),
                id_usuario_origem=session.get("id_usuario"),
                tipo="conexao",
                titulo="Nova conexão",
                mensagem=(
                    f"{session.get('nome_fantasia', 'Uma empresa')} "
                    "registrou uma conexão com sua empresa."
                ),
                link=url_for("geral.explorar")
            )

            flash(
                f"Conexão registrada com {empresa['nome_fantasia']}!",
                "sucesso"
            )

        else:

            flash(
                "Não foi possível registrar a conexão.",
                "erro"
            )

    except Exception:

        current_app.logger.exception(
            "Erro ao registrar conexão"
        )

        flash(
            "Não foi possível registrar a conexão.",
            "erro"
        )

        return redirect(url_for("geral.explorar"))

    return redirect(
        url_for("geral.empresa", id=id, conectado=1)
    )


# =========================================================
# STATUS DE ASSOCIAÇÃO
# =========================================================

@geral_bp.route("/api/status-associacao", methods=["GET"])
def api_status_associacao():

    # Administradores não recebem o convite.

    if session.get("admin"):
        return jsonify({
            "exibir_convite": False,
            "associada": True
        })

    # Usuários sem empresa vinculada não recebem o convite.

    id_empresa = session.get("id_empresa")

    if not id_empresa:
        return jsonify({
            "exibir_convite": False,
            "associada": True
        })

    try:

        empresa = db.execute_query("""
            SELECT associada
            FROM empresas
            WHERE id = ?
        """, id_empresa)

        # Se a empresa não for encontrada, não exibe o convite.

        if not empresa:
            return jsonify({
                "exibir_convite": False,
                "associada": True
            })

        associada = bool(empresa[0]["associada"])

        return jsonify({
            "exibir_convite": not associada,
            "associada": associada
        })

    except Exception:

        current_app.logger.exception(
            "Erro ao consultar status de associação da empresa."
        )

        return jsonify({
            "exibir_convite": False,
            "associada": True,
            "erro": "Não foi possível consultar a associação."
        }), 500


# =========================================================
# NOTIFICAÇÕES
# =========================================================

@geral_bp.route("/api/notificacoes", methods=["GET"])
@verificar_login()
@verificar_tipo("empresa")
def api_notificacoes():

    try:

        garantir_tabela_notificacoes()

        id_empresa = session.get("id_empresa")

        dados = db.execute_query("""
            SELECT
                n.id,
                n.tipo,
                n.titulo,
                n.mensagem,
                n.link,
                n.lida,
                strftime(
                    '%d/%m/%Y %H:%M',
                    n.data_criacao,
                    'localtime'
                ) AS data_formatada
            FROM notificacoes n
            WHERE n.id_empresa = ?
            ORDER BY n.data_criacao DESC, n.id DESC
            LIMIT 30
        """, id_empresa)

        notificacoes = [
            dict(item) for item in dados
        ] if dados else []

        quantidade = db.execute_query("""
            SELECT COUNT(*) AS total
            FROM notificacoes
            WHERE id_empresa = ? AND lida = 0
        """, id_empresa)

        nao_lidas = quantidade[0]["total"] if quantidade else 0

        return jsonify({
            "notificacoes": notificacoes,
            "nao_lidas": nao_lidas
        })

    except Exception:

        current_app.logger.exception(
            "Erro ao consultar notificações."
        )

        return jsonify({
            "notificacoes": [],
            "nao_lidas": 0,
            "erro": "Não foi possível carregar as notificações."
        }), 500


@geral_bp.route(
    "/api/notificacoes/<int:id>/lida",
    methods=["POST"]
)
@verificar_login()
@verificar_tipo("empresa")
def marcar_notificacao_lida(id):

    try:

        garantir_tabela_notificacoes()

        db.execute_non_query("""
            UPDATE notificacoes
            SET lida = 1
            WHERE id = ? AND id_empresa = ?
        """,
            id,
            session.get("id_empresa")
        )

        return jsonify({"sucesso": True})

    except Exception:

        current_app.logger.exception(
            "Erro ao marcar notificação como lida."
        )

        return jsonify({
            "sucesso": False,
            "erro": "Não foi possível atualizar a notificação."
        }), 500


@geral_bp.route(
    "/api/notificacoes/lidas",
    methods=["POST"]
)
@verificar_login()
@verificar_tipo("empresa")
def marcar_todas_notificacoes_lidas():

    try:

        garantir_tabela_notificacoes()

        db.execute_non_query("""
            UPDATE notificacoes
            SET lida = 1
            WHERE id_empresa = ? AND lida = 0
        """,
            session.get("id_empresa")
        )

        return jsonify({"sucesso": True})

    except Exception:

        current_app.logger.exception(
            "Erro ao marcar todas as notificações como lidas."
        )

        return jsonify({
            "sucesso": False,
            "erro": "Não foi possível atualizar as notificações."
        }), 500


@geral_bp.route("/404")
def pagina_404():
    return render_template("404.html"), 404