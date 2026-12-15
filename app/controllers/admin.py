
from flask import Blueprint, render_template, request, redirect, url_for, flash, session, current_app, jsonify
from ..models.classes import *
from ..models.database import Database
from ..utils import *
from ..notificacoes import notificar_empresas_ativas

admin_bp = Blueprint('admin', __name__)
db = Database()


@admin_bp.route("/cadastro-admin", methods=["GET", "POST"])
@verificar_login()
@verificar_tipo("admin")
def cadastro_admin():

    if request.method == "GET":
        return render_template("admins/cadastro-admin.html")

    nome = texto_simples(request.form.get("nome", "")).strip()
    senha = request.form.get("senha", "").strip()

    erros = []

    if len(nome) < 2:
        erros.append("Informe o nome completo do administrador.")

    if len(nome) > 255:
        erros.append("O nome deve ter no máximo 255 caracteres.")

    if len(senha) < 6:
        erros.append("A senha deve ter pelo menos 6 caracteres.")
    elif len(senha) > 128:
        erros.append("A senha deve ter no máximo 128 caracteres.")
    else:
        # O login de administrador usa só a senha: ela precisa ser única.
        for admin in db.execute_query("SELECT senha FROM admins"):
            if senha_confere(admin["senha"], senha):
                erros.append("Essa senha já está em uso por outro administrador. Escolha outra.")
                break

    if erros:

        for erro in erros:
            flash(erro, "erro")

        return render_template("admins/cadastro-admin.html"), 400

    def marcado(*campos):
        return 1 if any(request.form.get(c) == "1" for c in campos) else 0

    db.execute_non_query("""
        INSERT INTO admins (
            nome, senha, gerenciar_empresas,
            registrar_associacoes, ver_estatisticas_gerais,
            ver_relatorios, publicar_eventos, gerenciar_eventos
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """,
        nome,
        gerar_hash_senha(senha),
        marcado("gerenciar_empresas"),
        marcado("gerenciar_associacoes", "registrar_associacoes"),
        marcado("ver_estatisticas_gerais"),
        marcado("ver_relatorios"),
        marcado("publicar_eventos"),
        marcado("gerenciar_eventos")
    )

    flash(f"A conta de {nome.split()[0]} foi criada com sucesso!", "sucesso")
    return redirect(url_for("admin.painel"))


@admin_bp.route("/painel")
@verificar_login()
@verificar_tipo("admin")
def painel():

    empresas = []
    dados = db.execute_query("SELECT * FROM empresas")

    for i in dados:
        empresa = {
            "id": i["id"],
            "nome_fantasia": i["nome_fantasia"],
            "razao_social": i["razao_social"],
            "cnpj": i["cnpj"],
            "data_criacao": i["data_criacao"],
            "email1": i["email1"],
            "email2": i["email2"],
            "email3": i["email3"],
            "telefone1": i["telefone1"],
            "telefone2": i["telefone2"],
            "telefone3": i["telefone3"],
            "preferencia_contato1": i["preferencia_contato1"],
            "preferencia_contato2": i["preferencia_contato2"],
            "preferencia_contato3": i["preferencia_contato3"],
            "nome_contato1": i["nome_contato1"],
            "nome_contato2": i["nome_contato2"],
            "nome_contato3": i["nome_contato3"],
            "categorias": i["categorias"],
            "nome_drmd": i["nome_drmd"],
            "associada": i["associada"],
            "buscadora": i["buscadora"],
            "fornecedora": i["fornecedora"],
            "total_acessos": i["total_acessos"],
            "total_conexoes": i["total_conexoes"],
            "total_parcerias": i["total_parcerias"],
            "data_registro": i["data_registro"],
            "status": i["status"]
        }
        empresas.append(empresa)

    empresas_associadas = []
    dados = db.execute_query("SELECT * FROM empresas WHERE associada = ?", 1)

    for i in dados:
        empresa = {
            "id": i["id"],
            "nome_fantasia": i["nome_fantasia"],
            "razao_social": i["razao_social"],
            "cnpj": i["cnpj"],
            "data_criacao": i["data_criacao"],
            "email1": i["email1"],
            "email2": i["email2"],
            "email3": i["email3"],
            "telefone1": i["telefone1"],
            "telefone2": i["telefone2"],
            "telefone3": i["telefone3"],
            "preferencia_contato1": i["preferencia_contato1"],
            "preferencia_contato2": i["preferencia_contato2"],
            "preferencia_contato3": i["preferencia_contato3"],
            "nome_contato1": i["nome_contato1"],
            "nome_contato2": i["nome_contato2"],
            "nome_contato3": i["nome_contato3"],
            "categorias": i["categorias"],
            "nome_drmd": i["nome_drmd"],
            "associada": i["associada"],
            "buscadora": i["buscadora"],
            "fornecedora": i["fornecedora"],
            "total_acessos": i["total_acessos"],
            "total_conexoes": i["total_conexoes"],
            "total_parcerias": i["total_parcerias"],
            "data_registro": i["data_registro"],
            "status": i["status"]
        }
        empresas_associadas.append(empresa)

    conexoes = db.execute_query("SELECT SUM(total_conexoes) AS total FROM empresas")
    total_conexoes = conexoes[0]["total"] or 0

    parcerias = []
    dados = db.execute_query("""
        SELECT p.*, f.nome_fantasia AS nome_fornecedor, c.nome_fantasia AS nome_cliente
        FROM parcerias p
        LEFT JOIN empresas f ON f.id = p.id_fornecedor
        LEFT JOIN empresas c ON c.id = p.id_cliente
        ORDER BY p.id DESC
    """)

    for i in dados:
        parceria = {
            "id": i["id"],
            "id_fornecedor": i["id_fornecedor"],
            "id_cliente": i["id_cliente"],
            "nome_fornecedor": i["nome_fornecedor"],
            "nome_cliente": i["nome_cliente"],
            "valor": i["valor"],
            "status": i["status"]
        }

        parcerias.append(parceria)

    valor = db.execute_query("SELECT SUM(valor) AS total FROM parcerias")
    valor_total = valor[0]["total"] or 0

    produtos_servicos = []
    dados = db.execute_query("""
        SELECT ps.*, e.nome_fantasia AS nome_empresa
        FROM produtos_servicos ps
        LEFT JOIN empresas e ON e.id = ps.id_empresa
    """)

    for i in dados:
        produto = {
            "id": i["id"],
            "id_empresa": i["id_empresa"],
            "nome_empresa": i["nome_empresa"],
            "nome": i["nome"],
            "preco": i["preco"],
            "unidade_medida": i["unidade_medida"],
            "categoria": i["categoria"],
            "descricao": i["descricao"],
            "tags": i["tags"],
            "status": i["status"]
        }

        produtos_servicos.append(produto)

    usuarios = []
    dados = db.execute_query("SELECT * FROM usuarios")

    for i in dados:
        usuario = {
            "id": i["id"],
            "id_empresa": i["id_empresa"],
            "cnpj": i["cnpj"],
            "nome": i["nome"],
            "adicionar_usuarios": i["adicionar_usuarios"],
            "gerenciar_usuarios": i["gerenciar_usuarios"],
            "editar_perfil": i["editar_perfil"],
            "ver_dados_estatisticos": i["ver_dados_estatisticos"],
            "ver_relatorios": i["ver_relatorios"],
            "adicionar_produtos_servicos": i["adicionar_produtos_servicos"],
            "gerenciar_produtos_servicos": i["gerenciar_produtos_servicos"],
            "fazer_conexoes": i["fazer_conexoes"],
            "fechar_parcerias": i["fechar_parcerias"],
            "status": i["status"]
        }

        usuarios.append(usuario)

    total_cnpjs_associados = db.execute_query(
        "SELECT COUNT(*) AS total FROM cnpjs_associados"
    )[0]["total"]

    cfg = {
        "min_conexoes": 20,
        "max_conversao": 5
    }

    return render_template(
        "admins/painel.html",
        empresas=empresas,
        empresas_associadas=empresas_associadas,
        total_conexoes=total_conexoes,
        parcerias=parcerias,
        valor_total=valor_total,
        produtos_servicos=produtos_servicos,
        usuarios=usuarios,
        total_cnpjs_associados=total_cnpjs_associados,
        nomes_empresas={e["id"]: e["nome_fantasia"] for e in empresas},
        cfg=cfg
    )


@admin_bp.route("/postar-eventos", methods=["POST"])
@verificar_login()
@verificar_tipo("admin")
@exigir_permissao("publicar_eventos")
def postar_evento():

    titulo = request.form.get("titulo", "").strip()
    texto = request.form.get("texto", "").strip()

    if not titulo or not texto:
        flash("Preencha o título e o texto do evento.", "erro")
        return redirect(url_for("geral.eventos"))

    if len(titulo) > 255:
        flash("O título do evento deve ter no máximo 255 caracteres.", "erro")
        return redirect(url_for("geral.eventos"))

    db.execute_non_query(
        "INSERT INTO eventos (titulo, texto) VALUES (?, ?)",
        titulo,
        texto
    )

    try:
        notificar_empresas_ativas(
            "Novo evento no CIESP Conecta",
            titulo,
            url_for("geral.eventos")
        )
    except Exception:
        current_app.logger.exception("Erro ao notificar empresas sobre o evento")

    flash("Evento publicado com sucesso.", "sucesso")
    return redirect(url_for("geral.eventos"))


@admin_bp.route("/excluir-evento/<int:id>", methods=["POST", "DELETE"])
@verificar_login()
@verificar_tipo("admin")
@exigir_permissao("gerenciar_eventos", json=True)
def excluir_evento(id):

    db.execute_non_query(
        "DELETE FROM eventos WHERE id = ?",
        id
    )

    # A tela exclui com fetch(DELETE); o formulário antigo usava POST.
    if request.method == "DELETE":
        return jsonify({"mensagem": "Evento excluído com sucesso."}), 200

    flash("Evento excluído com sucesso.", "sucesso")
    return redirect(url_for("geral.eventos"))


@admin_bp.route("/empresas", methods=["GET"])
@verificar_login()
@verificar_tipo("admin")
def empresas():

    try:
        dados = db.execute_query("""
            SELECT
                id,
                nome_fantasia,
                razao_social,
                cnpj,
                data_criacao,
                email1,
                telefone1,
                nome_contato1,
                categorias,
                nome_drmd,
                associada,
                buscadora,
                fornecedora,
                total_acessos,
                total_conexoes,
                total_parcerias,
                status
            FROM empresas
            ORDER BY nome_fantasia ASC
        """)

        empresas = [dict(item) for item in dados] if dados else []

        return render_template(
            "admins/empresas.html",
            empresas=empresas
        )

    except Exception as erro:
        current_app.logger.exception("Erro ao carregar empresas")
        flash(f"Erro ao carregar empresas: {erro}", "erro")
        return redirect(url_for("admin.painel"))


# =========================================================
# PERFIL ADMINISTRATIVO DA EMPRESA
# =========================================================

@admin_bp.route("/admin/empresa/<int:id>", methods=["GET"])
@verificar_login()
@verificar_tipo("admin")
def perfil_empresa(id):

    try:
        dados_empresa = db.execute_query("""
            SELECT *
            FROM empresas
            WHERE id = ?
        """, id)

        if not dados_empresa:
            flash("Empresa não encontrada.", "erro")
            return redirect(url_for("admin.empresas"))

        empresa = dict(dados_empresa[0])

        empresa["categorias_lista"] = [
            categoria.strip()
            for categoria in str(empresa.get("categorias") or "").split(",")
            if categoria.strip()
        ]

        dados_produtos = db.execute_query("""
            SELECT *
            FROM produtos_servicos
            WHERE id_empresa = ?
            ORDER BY id DESC
        """, id)

        produtos = [
            dict(item) for item in dados_produtos
        ] if dados_produtos else []

        dados_usuarios = db.execute_query("""
            SELECT *
            FROM usuarios
            WHERE id_empresa = ?
            ORDER BY nome ASC
        """, id)

        usuarios = [
            dict(item) for item in dados_usuarios
        ] if dados_usuarios else []

        return render_template(
            "admins/perfil-empresa.html",
            empresa=empresa,
            produtos=produtos,
            usuarios=usuarios
        )

    except Exception:
        current_app.logger.exception(
            "Erro ao carregar perfil administrativo da empresa."
        )

        flash(
            "Não foi possível carregar as informações da empresa.",
            "erro"
        )

        return redirect(url_for("admin.empresas"))


@admin_bp.route("/produtos-servicos", methods=["GET"])
@verificar_login()
@verificar_tipo("admin")
def produtos_servicos():

    try:
        dados = db.execute_query("""
            SELECT
                ps.id,
                ps.id_empresa,
                ps.nome,
                ps.estoque,
                e.nome_fantasia,
                e.cnpj,
                ps.preco,
                ps.unidade_medida,
                ps.categoria,
                ps.descricao,
                ps.tags,
                ps.status
            FROM produtos_servicos ps
            LEFT JOIN empresas e ON e.id = ps.id_empresa
            ORDER BY e.nome_fantasia ASC
        """)

        produtos_servicos = [
            dict(item) for item in dados
        ] if dados else []

        return render_template(
            "admins/produtos-servicos.html",
            produtos_servicos=produtos_servicos
        )

    except Exception as erro:
        current_app.logger.exception(
            "Erro ao carregar produtos e serviços"
        )

        flash(
            f"Erro ao carregar produtos e serviços: {erro}",
            "erro"
        )

        return redirect(url_for("admin.painel"))


@admin_bp.route("/produto-servico/<int:id>", methods=["GET"])
@verificar_login()
@verificar_tipo("admin")
def produto_servico(id):

    try:
        dados_produto = db.execute_query("""
            SELECT
                ps.*,
                e.nome_fantasia,
                e.razao_social,
                e.cnpj
            FROM produtos_servicos ps
            LEFT JOIN empresas e ON e.id = ps.id_empresa
            WHERE ps.id = ?
        """, id)

        if not dados_produto:
            flash("Produto ou serviço não encontrado.", "erro")
            return redirect(url_for("admin.produtos_servicos"))

        produto = dict(dados_produto[0])

        produto["tags_lista"] = [
            tag.strip()
            for tag in str(produto.get("tags") or "").replace(";", ",").split(",")
            if tag.strip()
        ]

        dados_relacionados = db.execute_query("""
            SELECT *
            FROM produtos_servicos
            WHERE id_empresa = ?
              AND id != ?
            ORDER BY id DESC
        """, produto["id_empresa"], id)

        produtos_relacionados = [
            dict(item) for item in dados_relacionados
        ] if dados_relacionados else []

        return render_template(
            "admins/perfil-produto-servico.html",
            produto=produto,
            produtos_relacionados=produtos_relacionados
        )

    except Exception:
        current_app.logger.exception(
            "Erro ao carregar perfil administrativo do produto/serviço."
        )

        flash(
            "Não foi possível carregar as informações do produto ou serviço.",
            "erro"
        )

        return redirect(url_for("admin.produtos_servicos"))
