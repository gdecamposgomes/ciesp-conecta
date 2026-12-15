
import os
from datetime import date
from flask import Blueprint, render_template, request, redirect, url_for, flash, session, current_app, jsonify
from ..models.classes import *
from ..models.database import Database
from ..utils import *
from ..notificacoes import (
    garantir_tabela_notificacoes,
    criar_notificacao
)

empresa_bp = Blueprint('empresa', __name__)
db = Database()


def usuario_empresa_associada():

    id_usuario = session.get("id_usuario")

    if not id_usuario:
        return False

    usuario = db.execute_query("""
        SELECT e.associada
        FROM usuarios u
        INNER JOIN empresas e ON e.id = u.id_empresa
        WHERE u.id = ?
    """, id_usuario)

    if not usuario:
        return False

    associada = usuario[0]["associada"]

    return str(associada).strip().lower() in (
        "1", "true", "sim", "yes"
    )


def salvar_imagem_empresa(imagem, id_empresa):

    if imagem and imagem.filename:

        arquivo = f"empresa-{id_empresa}.png"

        pasta = os.path.join(
            current_app.config["UPLOAD_FOLDER"],
            "empresas"
        )

        os.makedirs(pasta, exist_ok=True)

        caminho = os.path.join(
            pasta,
            arquivo
        )

        imagem.save(caminho)

        return arquivo

    return None


def garantir_coluna_imagem_empresa(db):

    colunas = db.execute_query(
        "PRAGMA table_info(empresas)"
    )

    nomes_colunas = [
        coluna["name"] for coluna in colunas
    ]

    if "imagem" not in nomes_colunas:

        db.execute_non_query("""
            ALTER TABLE empresas
            ADD COLUMN imagem TEXT
        """)


def notificar_parceria(
    id_empresa,
    id_empresa_origem,
    id_usuario_origem,
    tipo,
    titulo,
    mensagem
):

    try:

        garantir_tabela_notificacoes()

        criar_notificacao(
            id_empresa=id_empresa,
            id_empresa_origem=id_empresa_origem,
            id_usuario_origem=id_usuario_origem,
            tipo=tipo,
            titulo=titulo,
            mensagem=mensagem,
            link=url_for("empresa.parcerias")
        )

    except Exception:

        current_app.logger.exception(
            "Erro ao criar notificação de parceria."
        )


# =========================================================
# VALIDAÇÃO DOS DADOS DA EMPRESA (cadastro e edição)
# =========================================================

def validar_dados_empresa(form, categorias, cadastro=True, associada=False):
    """
    Valida os campos comuns ao cadastro e à edição da empresa.

    Devolve (dados, erros): `dados` com os valores já limpos e `erros`
    com mensagens claras, uma para cada problema encontrado.
    """

    erros = []
    dados = {}

    def texto(*nomes):
        for nome in nomes:
            if nome in form:
                return texto_simples(form.get(nome, "")).strip()
        return ""

    # Nomes

    dados["nome_fantasia"] = texto("nome-fantasia", "nome_fantasia")
    dados["razao_social"] = texto("razao-social", "razao_social")

    if len(dados["nome_fantasia"]) < 2:
        erros.append("Informe o nome fantasia da empresa.")

    if len(dados["razao_social"]) < 2:
        erros.append("Informe a razão social da empresa.")

    if len(dados["nome_fantasia"]) > 255 or len(dados["razao_social"]) > 255:
        erros.append("Nome fantasia e razão social devem ter no máximo 255 caracteres.")

    # E-mails

    for i in (1, 2, 3):

        email = texto(f"e-mail{i}", f"email{i}")
        dados[f"email{i}"] = email

        if i == 1 and not email:
            erros.append("Informe o e-mail principal da empresa.")
        elif email and not email_valido(email):
            erros.append(f"O e-mail {i} informado não é válido.")

    # Telefones e contatos

    for i in (1, 2, 3):

        telefone = texto(f"telefone{i}")
        nome_contato = texto(f"nome-contato{i}", f"nome_contato{i}")
        preferencia = texto(f"preferencia-contato{i}", f"preferencia_contato{i}")

        if i > 1 and not telefone:
            telefone = nome_contato = preferencia = ""

        if i == 1 or telefone:

            if not telefone_valido(telefone):
                erros.append(
                    f"Informe um telefone {i} válido, com DDD (10 ou 11 números)."
                )

            if i == 1 and not nome_contato:
                erros.append("Informe com quem tratar no contato 1.")

            if len(nome_contato) > 100:
                erros.append(f"O nome do contato {i} deve ter no máximo 100 caracteres.")

            if "@" in nome_contato:
                erros.append(f"No contato {i}, informe somente o nome (sem e-mail).")

            if not preferencia and i > 1:
                preferencia = "ligacao"

            if not preferencia_contato_valida(preferencia):
                erros.append(f"Escolha a preferência de contato do contato {i}.")

        dados[f"telefone{i}"] = telefone
        dados[f"nome_contato{i}"] = nome_contato
        dados[f"preferencia_contato{i}"] = preferencia

    # Categorias (tags)

    categorias = [c.strip() for c in categorias if c and c.strip()]
    categorias = list(dict.fromkeys(categorias))

    if not categorias:
        erros.append("Selecione pelo menos uma categoria.")
    elif cadastro and any(c not in TODAS_CATEGORIAS for c in categorias):
        erros.append("Há categorias inválidas na seleção.")

    dados["categorias"] = categorias

    # Localidade

    dados["nome_drmd"] = texto("nome-drmd", "nome_drmd") or "Rio Claro"

    if len(dados["nome_drmd"]) > 255:
        erros.append("A localidade deve ter no máximo 255 caracteres.")

    # Atuação: só empresas associadas podem ser buscadoras/fornecedoras

    marcou_buscadora = str(form.get("buscadora", "")).lower() in ("1", "true", "on", "yes")
    marcou_fornecedora = str(form.get("fornecedora", "")).lower() in ("1", "true", "on", "yes")

    dados["buscadora"] = 1 if associada and marcou_buscadora else 0
    dados["fornecedora"] = 1 if associada and marcou_fornecedora else 0

    if associada and not (dados["buscadora"] or dados["fornecedora"]):
        erros.append("Marque se a empresa é buscadora, fornecedora ou ambas.")

    return dados, erros


def reexibir_cadastro_empresa(erros, status=400):

    for erro in erros[:5]:
        flash(erro, "erro")

    return render_template(
        "empresas/cadastro-empresa.html",
        valores=request.form,
        categorias_marcadas=request.form.getlist("categoria")
    ), status


@empresa_bp.route("/cadastro-empresa", methods=["GET", "POST"])
@verificar_login(requer_login=False)
@verificar_tipo("empresa")
def cadastro_empresa():

    if request.method == "GET":
        return render_template("empresas/cadastro-empresa.html", valores={}, categorias_marcadas=[])

    cnpj_digitado = request.form.get("cnpj", "").strip()
    data_criacao = request.form.get("data_criacao", "").strip()
    nome_usuario = texto_simples(request.form.get("nome", "")).strip()
    senha = request.form.get("senha", "").strip()
    arquivo_imagem = request.files.get("imagem")

    associada = cnpj_associado(cnpj_digitado)

    dados, erros = validar_dados_empresa(
        request.form,
        request.form.getlist("categoria") or request.form.getlist("categorias"),
        cadastro=True,
        associada=associada
    )

    # CNPJ

    cnpj_valido, _ = validar_documento(cnpj_digitado)

    if not cnpj_valido:
        erros.append("O CNPJ informado não é válido.")
    else:
        cnpj = formatar_cnpj(cnpj_digitado)

        existentes = db.execute_query("SELECT cnpj FROM empresas")

        if any(normalizar_cnpj(e["cnpj"]) == normalizar_cnpj(cnpj) for e in existentes):
            erros.append("Já existe uma empresa cadastrada com esse CNPJ.")

    # Data de criação

    try:
        data_obj = date.fromisoformat(data_criacao)

        if data_obj > date.today():
            erros.append("A data de criação da empresa não pode ser uma data futura.")
        elif data_obj.year < 1900:
            erros.append("Informe uma data de criação válida.")
    except ValueError:
        erros.append("Informe a data de criação da empresa.")

    # Usuário dono

    if len(nome_usuario) < 2:
        erros.append("Informe o seu nome completo.")

    if len(nome_usuario) > 255:
        erros.append("O seu nome deve ter no máximo 255 caracteres.")

    if len(senha) < 6:
        erros.append("A senha deve ter pelo menos 6 caracteres.")

    if len(senha) > 128:
        erros.append("A senha deve ter no máximo 128 caracteres.")

    # Imagem

    try:
        validar_imagem_upload(arquivo_imagem)
    except ValueError as erro:
        erros.append(str(erro))

    if erros:
        return reexibir_cadastro_empresa(erros)

    # Grava empresa e usuário juntos: se um falhar, nenhum dos dois fica salvo.

    conn = db.get_conn()

    try:

        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO empresas (
                nome_fantasia, razao_social, cnpj, data_criacao, email1, email2, email3,
                telefone1, nome_contato1, preferencia_contato1,
                telefone2, nome_contato2, preferencia_contato2,
                telefone3, nome_contato3, preferencia_contato3,
                categorias, nome_drmd, associada, buscadora, fornecedora
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            dados["nome_fantasia"], dados["razao_social"], cnpj, data_criacao,
            dados["email1"], dados["email2"], dados["email3"],
            dados["telefone1"], dados["nome_contato1"], dados["preferencia_contato1"],
            dados["telefone2"], dados["nome_contato2"], dados["preferencia_contato2"],
            dados["telefone3"], dados["nome_contato3"], dados["preferencia_contato3"],
            ",".join(dados["categorias"]), dados["nome_drmd"],
            1 if associada else 0, dados["buscadora"], dados["fornecedora"]
        ))

        id_empresa = cursor.lastrowid

        cursor.execute("""
            INSERT INTO usuarios (
                nome, cnpj, id_empresa, senha,
                adicionar_usuarios, gerenciar_usuarios, editar_perfil,
                ver_dados_estatisticos, ver_relatorios,
                adicionar_produtos_servicos, gerenciar_produtos_servicos,
                fazer_conexoes, fechar_parcerias
            )
            VALUES (?, ?, ?, ?, 1, 1, 1, 1, 1, 1, 1, 1, 1)
        """, (nome_usuario, cnpj, id_empresa, gerar_hash_senha(senha)))

        id_usuario = cursor.lastrowid

        conn.commit()

    except Exception:

        conn.rollback()

        current_app.logger.exception("Erro ao cadastrar empresa")

        return reexibir_cadastro_empresa(
            ["Não foi possível concluir o cadastro. Tente novamente em instantes."],
            status=500
        )

    if arquivo_imagem and arquivo_imagem.filename:
        salvar_imagem_empresa(arquivo_imagem, id_empresa)

    session.clear()

    session.permanent = True
    session["id_usuario"] = id_usuario
    session["id_empresa"] = id_empresa
    session["nome"] = nome_usuario.split()[0]
    session["nome_fantasia"] = dados["nome_fantasia"]
    session["cnpj"] = cnpj

    for permissao in (
        "adicionar_usuarios", "gerenciar_usuarios", "editar_perfil",
        "ver_dados_estatisticos", "ver_relatorios",
        "adicionar_produtos_servicos", "gerenciar_produtos_servicos",
        "fazer_conexoes", "fechar_parcerias"
    ):
        session[permissao] = 1

    flash("Sua conta foi criada com sucesso! Seja bem-vindo(a) ao CIESP Conecta.", "sucesso")
    return redirect(url_for("geral.index"))


@empresa_bp.route("/cadastro-usuario", methods=["GET", "POST"])
@verificar_login()
@verificar_tipo("empresa")
@exigir_permissao("adicionar_usuarios")
def cadastro_usuario():

    if request.method == "GET":
        return render_template("empresas/cadastro-usuario.html")

    nome = texto_simples(request.form.get("nome", "")).strip()
    senha = request.form.get("senha", "").strip()

    erros = []

    if len(nome) < 2:
        erros.append("Informe o nome completo do usuário.")

    if len(nome) > 255:
        erros.append("O nome deve ter no máximo 255 caracteres.")

    if len(senha) < 6:
        erros.append("A senha deve ter pelo menos 6 caracteres.")
    elif len(senha) > 128:
        erros.append("A senha deve ter no máximo 128 caracteres.")
    elif senha_ja_usada_na_empresa(session.get("id_empresa"), senha):
        erros.append(
            "Já existe um usuário da sua empresa com essa senha. "
            "Escolha outra, pois o login é feito por CNPJ e senha."
        )

    if erros:

        for erro in erros:
            flash(erro, "erro")

        return render_template("empresas/cadastro-usuario.html", valores=request.form), 400

    permissoes = [
        "adicionar_usuarios", "gerenciar_usuarios", "editar_perfil",
        "ver_dados_estatisticos", "ver_relatorios",
        "adicionar_produtos_servicos", "gerenciar_produtos_servicos",
        "fazer_conexoes", "fechar_parcerias"
    ]

    valores_permissoes = [
        1 if request.form.get(permissao) == "1" else 0
        for permissao in permissoes
    ]

    db.execute_non_query(f"""
        INSERT INTO usuarios (
            id_empresa, nome, cnpj, senha,
            {", ".join(permissoes)}
        )
        VALUES (?, ?, ?, ?, {", ".join("?" for _ in permissoes)})
    """, session.get("id_empresa"), nome, session.get("cnpj"),
        gerar_hash_senha(senha), *valores_permissoes)

    flash(f"A conta de {nome.split()[0]} foi criada com sucesso!", "sucesso")
    return redirect(url_for("empresa.perfil"))


@empresa_bp.route("/perfil", methods=["GET"])
@verificar_login()
@verificar_tipo("empresa")
def perfil():

    dado = db.execute_query("""
        SELECT id, nome_fantasia, razao_social, cnpj, data_criacao,
            email1, email2, email3,
            telefone1, preferencia_contato1, nome_contato1,
            telefone2, preferencia_contato2, nome_contato2,
            telefone3, preferencia_contato3, nome_contato3,
            categorias, nome_drmd, associada, buscadora, fornecedora,
            total_acessos, total_conexoes, total_parcerias, status
        FROM empresas
        WHERE id = ?
    """, session["id_empresa"])

    if not dado:
        flash("Empresa não encontrada.", "erro")
        return redirect(url_for("geral.index"))

    return render_template("empresas/perfil.html", dados=dict(dado[0]))


@empresa_bp.route("/editar-perfil", methods=["GET", "POST", "PUT"])
@verificar_login()
@verificar_tipo("empresa")
def editar_perfil():

    if not session.get("editar_perfil"):

        if request.method == "GET":
            flash("Você não tem permissão para editar o perfil da empresa.", "erro")
            return redirect(url_for("empresa.perfil"))

        return jsonify({
            "mensagem": "Você não tem permissão para editar o perfil da empresa."
        }), 403

    garantir_coluna_imagem_empresa(db)

    if request.method == "GET":

        empresa = empresa_da_sessao(db)

        if not empresa:
            flash("Empresa não encontrada.", "erro")
            return redirect(url_for("geral.index"))

        return render_template(
            "empresas/editar-perfil.html",
            empresa=empresa
        )

    try:

        dados = request.get_json(silent=True)

        if not isinstance(dados, dict):
            dados = request.form.to_dict()
            categorias = request.form.getlist("categoria")
        else:
            categorias = dados.get("categoria") or dados.get("categorias") or []

            if isinstance(categorias, str):
                categorias = categorias.split(",")

        arquivo_imagem = request.files.get("foto_empresa")

        if not dados and not (arquivo_imagem and arquivo_imagem.filename):
            return jsonify({"mensagem": "Nenhum dado foi enviado."}), 400

        empresa = empresa_da_sessao(db)

        if not empresa:
            return jsonify({"mensagem": "Empresa não encontrada."}), 404

        associada = bool(empresa["associada"])

        novos, erros = validar_dados_empresa(
            dados,
            categorias,
            cadastro=False,
            associada=associada
        )

        # Senha do usuário conectado (opcional)

        nova_senha = str(dados.get("senha", "")).strip()

        if nova_senha:

            if len(nova_senha) < 6:
                erros.append("A nova senha deve ter pelo menos 6 caracteres.")
            elif len(nova_senha) > 128:
                erros.append("A nova senha deve ter no máximo 128 caracteres.")
            elif senha_ja_usada_na_empresa(
                session["id_empresa"], nova_senha, ignorar_usuario=session["id_usuario"]
            ):
                erros.append(
                    "Outro usuário da sua empresa já usa essa senha. Escolha uma diferente."
                )

        try:
            validar_imagem_upload(arquivo_imagem)
        except ValueError as erro:
            erros.append(str(erro))

        if erros:
            return jsonify({"mensagem": " ".join(erros), "erros": erros}), 400

        novos["categorias"] = ",".join(novos["categorias"])

        colunas = [
            "nome_fantasia", "razao_social",
            "email1", "email2", "email3",
            "telefone1", "preferencia_contato1", "nome_contato1",
            "telefone2", "preferencia_contato2", "nome_contato2",
            "telefone3", "preferencia_contato3", "nome_contato3",
            "categorias", "nome_drmd", "buscadora", "fornecedora"
        ]

        valores = [novos[coluna] for coluna in colunas]

        if arquivo_imagem and arquivo_imagem.filename:
            colunas.append("imagem")
            valores.append(salvar_imagem_empresa(arquivo_imagem, session["id_empresa"]))

        db.execute_non_query(
            "UPDATE empresas SET "
            + ", ".join(f"{coluna} = ?" for coluna in colunas)
            + " WHERE id = ?",
            *valores,
            session["id_empresa"]
        )

        if nova_senha:
            db.execute_non_query(
                "UPDATE usuarios SET senha = ? WHERE id = ?",
                gerar_hash_senha(nova_senha),
                session["id_usuario"]
            )

        session["nome_fantasia"] = novos["nome_fantasia"]

        return jsonify({
            "mensagem": "Perfil atualizado com sucesso."
        }), 200

    except Exception:

        current_app.logger.exception(
            "Erro ao atualizar perfil da empresa"
        )

        return jsonify({
            "mensagem": "Erro ao atualizar perfil."
        }), 500


@empresa_bp.route("/meus-produtos-servicos", methods=["GET"])
@verificar_login()
@verificar_tipo("empresa")
def meus_produtos_servicos():

    if not usuario_empresa_associada():

        flash(
            "O gerenciamento de produtos e serviços está disponível somente para empresas associadas.",
            "erro"
        )

        return redirect(url_for("geral.explorar"))

    garantir_colunas_produtos(db)

    empresa = empresa_da_sessao(db)

    if not empresa:
        flash("Empresa não encontrada.", "erro")
        return redirect(url_for("geral.index"))

    dado = db.execute_query("""
        SELECT *
        FROM produtos_servicos
        WHERE id_empresa = ?
        ORDER BY id DESC
    """, session["id_empresa"])

    produtos = [dict(item) for item in dado] if dado else []

    return render_template(
        "empresas/gerenciar-produtos.html",
        produtos=produtos,
        empresa=empresa
    )


# =========================================================
# SOLICITAR PARCERIA
# =========================================================

def registrar_solicitacao_parceria(id_empresa, id_produto=None):

    id_cliente = session.get("id_empresa")

    if not id_cliente:
        flash("Não foi possível identificar sua empresa.", "erro")
        return redirect(url_for("geral.explorar"))

    if not session.get("fechar_parcerias"):
        flash("Você não tem permissão para solicitar parcerias.", "erro")
        return redirect(url_for("geral.explorar"))

    if int(id_cliente) == int(id_empresa):
        flash("Sua empresa não pode solicitar parceria com ela mesma.", "erro")
        return redirect(url_for("geral.explorar"))

    empresa_destino = db.execute_query("""
        SELECT id, nome_fantasia
        FROM empresas
        WHERE id = ?
          AND status = 'Ativo'
    """, id_empresa)

    if not empresa_destino:
        flash("Empresa não encontrada ou indisponível.", "erro")
        return redirect(url_for("geral.explorar"))

    if id_produto is not None:

        produto = db.execute_query("""
            SELECT
                p.id,
                p.id_empresa,
                p.nome,
                p.preco,
                p.status
            FROM produtos_servicos p
            WHERE p.id = ?
              AND p.id_empresa = ?
              AND p.status = 'Ativo'
        """, id_produto, id_empresa)

        if not produto:
            flash("Produto ou serviço não encontrado ou indisponível.", "erro")
            return redirect(url_for("geral.explorar"))

        produto = dict(produto[0])
        nome_produto = produto["nome"]
        valor = produto["preco"] or 0

    else:
        nome_produto = "Parceria geral"
        valor = 0

    pedido_existente = db.execute_query("""
        SELECT id
        FROM parcerias
        WHERE id_fornecedor = ?
          AND id_cliente = ?
          AND produto = ?
          AND status = 'Pendente'
        LIMIT 1
    """, id_empresa, id_cliente, nome_produto)

    if pedido_existente:
        flash(
            "Sua empresa já possui uma solicitação pendente para esta parceria.",
            "erro"
        )
        return redirect(url_for("empresa.parcerias"))

    try:

        db.execute_non_query("""
            INSERT INTO parcerias (
                id_fornecedor,
                id_cliente,
                valor,
                produto,
                status
            )
            VALUES (?, ?, ?, ?, ?)
        """,
            id_empresa,
            id_cliente,
            valor,
            nome_produto,
            "Pendente"
        )

        notificar_parceria(
            id_empresa=id_empresa,
            id_empresa_origem=id_cliente,
            id_usuario_origem=session.get("id_usuario"),
            tipo="parceria",
            titulo="Nova solicitação de parceria",
            mensagem=(
                f"{session.get('nome_fantasia', 'Uma empresa')} "
                f"solicitou uma parceria: '{nome_produto}'."
            )
        )

        flash("Solicitação de parceria enviada com sucesso!", "sucesso")

    except Exception:

        current_app.logger.exception(
            "Erro ao registrar solicitação de parceria."
        )

        flash(
            "Não foi possível registrar a solicitação de parceria.",
            "erro"
        )

    return redirect(url_for("empresa.parcerias"))


# Solicitação vinculada a um produto ou serviço
@empresa_bp.route(
    "/efetuar-parceria/<int:id_empresa>/<int:id_produto>",
    methods=["POST"]
)
@verificar_login()
@verificar_tipo("empresa")
def efetuar_parceria(id_empresa, id_produto):

    return registrar_solicitacao_parceria(
        id_empresa=id_empresa,
        id_produto=id_produto
    )


# Solicitação geral pelo perfil da empresa
@empresa_bp.route(
    "/efetuar-parceria/<int:id_empresa>",
    methods=["POST"]
)
@verificar_login()
@verificar_tipo("empresa")
def efetuar_parceria_geral(id_empresa):

    return registrar_solicitacao_parceria(
        id_empresa=id_empresa
    )

# =========================================================
# ACEITAR SOLICITAÇÃO
# =========================================================

@empresa_bp.route(
    "/fechar-parceria/<int:id>",
    methods=["POST"]
)
@verificar_login()
@verificar_tipo("empresa")
@exigir_permissao("fechar_parcerias")
def fechar_parceria(id):

    id_empresa = session.get("id_empresa")

    parceria = db.execute_query("""
        SELECT *
        FROM parcerias
        WHERE id = ?
          AND id_fornecedor = ?
          AND status = 'Pendente'
    """, id, id_empresa)

    if not parceria:
        flash("Solicitação não encontrada ou não disponível para aceitação.", "erro")
        return redirect(url_for("empresa.parcerias"))

    parceria = dict(parceria[0])

    db.execute_non_query("""
        UPDATE parcerias
        SET status = 'Aceita'
        WHERE id = ?
          AND id_fornecedor = ?
          AND status = 'Pendente'
    """, id, id_empresa)

    db.execute_non_query("""
        UPDATE empresas
        SET total_parcerias = COALESCE(total_parcerias, 0) + 1
        WHERE id IN (?, ?)
    """, id_empresa, parceria["id_cliente"])

    notificar_parceria(
        id_empresa=parceria["id_cliente"],
        id_empresa_origem=id_empresa,
        id_usuario_origem=session.get("id_usuario"),
        tipo="parceria",
        titulo="Solicitação de parceria aceita",
        mensagem=(
            f"{session.get('nome_fantasia', 'A empresa fornecedora')} "
            f"aceitou sua solicitação para o produto "
            f"'{parceria['produto']}'."
        )
    )

    flash("Solicitação de parceria aceita!", "sucesso")

    return redirect(url_for("empresa.parcerias"))


# =========================================================
# RECUSAR SOLICITAÇÃO
# =========================================================

@empresa_bp.route(
    "/recusar-parceria/<int:id>",
    methods=["POST"]
)
@verificar_login()
@verificar_tipo("empresa")
@exigir_permissao("fechar_parcerias")
def recusar_parceria(id):

    id_empresa = session.get("id_empresa")

    parceria = db.execute_query("""
        SELECT *
        FROM parcerias
        WHERE id = ?
          AND id_fornecedor = ?
          AND status = 'Pendente'
    """, id, id_empresa)

    if not parceria:
        flash("Solicitação não encontrada ou não disponível para recusa.", "erro")
        return redirect(url_for("empresa.parcerias"))

    parceria = dict(parceria[0])

    db.execute_non_query("""
        UPDATE parcerias
        SET status = 'Recusada'
        WHERE id = ?
          AND id_fornecedor = ?
          AND status = 'Pendente'
    """, id, id_empresa)

    notificar_parceria(
        id_empresa=parceria["id_cliente"],
        id_empresa_origem=id_empresa,
        id_usuario_origem=session.get("id_usuario"),
        tipo="parceria",
        titulo="Solicitação de parceria recusada",
        mensagem=(
            f"{session.get('nome_fantasia', 'A empresa fornecedora')} "
            f"recusou sua solicitação para o produto "
            f"'{parceria['produto']}'."
        )
    )

    flash("Solicitação de parceria recusada.", "sucesso")

    return redirect(url_for("empresa.parcerias"))


# =========================================================
# CANCELAR SOLICITAÇÃO
# =========================================================

@empresa_bp.route(
    "/cancelar-parceria/<int:id>",
    methods=["POST"]
)
@verificar_login()
@verificar_tipo("empresa")
@exigir_permissao("fechar_parcerias")
def cancelar_parceria(id):

    id_empresa = session.get("id_empresa")

    parceria = db.execute_query("""
        SELECT *
        FROM parcerias
        WHERE id = ?
          AND id_cliente = ?
          AND status = 'Pendente'
    """, id, id_empresa)

    if not parceria:
        flash("Solicitação não encontrada ou não pode ser cancelada.", "erro")
        return redirect(url_for("empresa.parcerias"))

    parceria = dict(parceria[0])

    db.execute_non_query("""
        UPDATE parcerias
        SET status = 'Cancelada'
        WHERE id = ?
          AND id_cliente = ?
          AND status = 'Pendente'
    """, id, id_empresa)

    notificar_parceria(
        id_empresa=parceria["id_fornecedor"],
        id_empresa_origem=id_empresa,
        id_usuario_origem=session.get("id_usuario"),
        tipo="parceria",
        titulo="Solicitação de parceria cancelada",
        mensagem=(
            f"{session.get('nome_fantasia', 'Uma empresa')} "
            f"cancelou a solicitação para o produto "
            f"'{parceria['produto']}'."
        )
    )

    flash("Solicitação de parceria cancelada.", "sucesso")

    return redirect(url_for("empresa.parcerias"))


# =========================================================
# LISTAR PARCERIAS DA EMPRESA
# =========================================================

@empresa_bp.route("/parcerias", methods=["GET"])
@verificar_login()
@verificar_tipo("empresa")
def parcerias():

    id_empresa_atual = session.get("id_empresa")

    dados = db.execute_query("""
        SELECT
            p.id,
            p.id_fornecedor,
            p.id_cliente,
            p.valor,
            p.produto,
            p.status,
            fornecedor.nome_fantasia AS nome_fornecedor,
            cliente.nome_fantasia AS nome_cliente
        FROM parcerias p
        INNER JOIN empresas fornecedor
            ON fornecedor.id = p.id_fornecedor
        INNER JOIN empresas cliente
            ON cliente.id = p.id_cliente
        WHERE p.id_fornecedor = ?
           OR p.id_cliente = ?
        ORDER BY p.id DESC
    """, id_empresa_atual, id_empresa_atual)

    lista_parcerias = []

    if dados:

        for item in dados:

            parceria = dict(item)

            parceria["recebida"] = (
                int(parceria["id_fornecedor"]) == int(id_empresa_atual)
            )

            parceria["enviada"] = (
                int(parceria["id_cliente"]) == int(id_empresa_atual)
            )

            lista_parcerias.append(parceria)

    return render_template(
        "empresas/parcerias.html",
        parcerias=lista_parcerias
    )


@empresa_bp.route("/adicionar-produto-servico", methods=["POST"])
@verificar_tipo("empresa")
def adicionar_produto_servico():

    if not session.get("id_empresa"):
        return jsonify({"mensagem": "Você precisa estar conectado."}), 401

    if not usuario_empresa_associada():
        return jsonify({
            "mensagem": "Somente empresas associadas podem cadastrar produtos e serviços."
        }), 403

    if not session.get("adicionar_produtos_servicos"):
        return jsonify({"mensagem": "Você não tem permissão para adicionar produtos."}), 403

    garantir_colunas_produtos(db)

    dados = obter_dados_requisicao()

    if not dados:
        return jsonify({"mensagem": "Dados inválidos."}), 400

    id_produto = None
    imagem_salva = None

    try:

        produto = validar_produto(dados)

        validar_imagem_upload(request.files.get("imagem"))

        id_produto = db.execute_non_query("""
            INSERT INTO produtos_servicos (
                id_empresa, nome, preco, unidade_medida,
                categoria, estoque, descricao, tags, status, imagem
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, NULL)
        """, session["id_empresa"], produto["nome"], produto["preco"],
            produto["unidade_medida"], produto["categoria"], produto["estoque"],
            produto["descricao"], "", produto["status"])

        if id_produto is None:
            raise Exception("Não foi possível recuperar o ID do produto.")

        arquivo_imagem = request.files.get("imagem")

        if arquivo_imagem and arquivo_imagem.filename:

            imagem_salva = salvar_imagem_produto_servico(
                arquivo_imagem,
                id_produto
            )

            db.execute_non_query(
                "UPDATE produtos_servicos SET imagem = ? WHERE id = ?",
                imagem_salva,
                id_produto
            )

        return jsonify({
            "mensagem": "Produto cadastrado com sucesso."
        }), 201

    except ValueError as erro:

        if imagem_salva:
            excluir_arquivo_imagem(imagem_salva)

        if id_produto is not None:
            db.execute_non_query(
                "DELETE FROM produtos_servicos WHERE id = ?",
                id_produto
            )

        return jsonify({"mensagem": str(erro)}), 400

    except Exception:

        if imagem_salva:
            try:
                excluir_arquivo_imagem(imagem_salva)
            except Exception:
                current_app.logger.exception(
                    "Erro ao remover imagem após falha no cadastro"
                )

        if id_produto is not None:
            try:
                db.execute_non_query(
                    "DELETE FROM produtos_servicos WHERE id = ?",
                    id_produto
                )
            except Exception:
                current_app.logger.exception(
                    "Erro ao remover produto após falha no cadastro"
                )

        current_app.logger.exception("Erro ao adicionar produto")

        return jsonify({
            "mensagem": "Erro ao cadastrar produto."
        }), 500


@empresa_bp.route("/editar-produto-servico", methods=["PUT"])
@verificar_tipo("empresa")
def editar_produto_servico():

    if not session.get("id_empresa"):
        return jsonify({"mensagem": "Você precisa estar conectado."}), 401

    if not usuario_empresa_associada():
        return jsonify({
            "mensagem": "Somente empresas associadas podem editar produtos e serviços."
        }), 403

    if not session.get("gerenciar_produtos_servicos"):
        return jsonify({"mensagem": "Você não tem permissão para editar produtos."}), 403

    garantir_colunas_produtos(db)

    dados = obter_dados_requisicao()

    if not dados:
        return jsonify({"mensagem": "Dados inválidos."}), 400

    imagem_salva = None

    try:

        id_produto = int(dados.get("id"))
        produto = validar_produto(dados)

        existente = db.execute_query("""
            SELECT id, imagem
            FROM produtos_servicos
            WHERE id = ? AND id_empresa = ?
        """, id_produto, session["id_empresa"])

        if not existente:
            return jsonify({"mensagem": "Produto não encontrado."}), 404

        imagem_antiga = existente[0]["imagem"]
        arquivo_imagem = request.files.get("imagem")

        if arquivo_imagem and arquivo_imagem.filename:
            validar_imagem_upload(arquivo_imagem)
            imagem_salva = salvar_imagem_produto_servico(
                arquivo_imagem,
                id_produto
            )

        if imagem_salva:

            db.execute_non_query("""
                UPDATE produtos_servicos
                SET nome = ?, preco = ?, unidade_medida = ?, categoria = ?,
                    estoque = ?, descricao = ?, status = ?, imagem = ?
                WHERE id = ? AND id_empresa = ?
            """, produto["nome"], produto["preco"], produto["unidade_medida"],
                produto["categoria"], produto["estoque"], produto["descricao"],
                produto["status"], imagem_salva, id_produto, session["id_empresa"])

            # O arquivo tem sempre o mesmo nome: só apaga o antigo se for outro.
            if imagem_antiga and imagem_antiga != imagem_salva:
                excluir_arquivo_imagem(imagem_antiga)

        else:

            db.execute_non_query("""
                UPDATE produtos_servicos
                SET nome = ?, preco = ?, unidade_medida = ?, categoria = ?,
                    estoque = ?, descricao = ?, status = ?
                WHERE id = ? AND id_empresa = ?
            """, produto["nome"], produto["preco"], produto["unidade_medida"],
                produto["categoria"], produto["estoque"], produto["descricao"],
                produto["status"], id_produto, session["id_empresa"])

        return jsonify({
            "mensagem": "Produto atualizado com sucesso."
        }), 200

    except (ValueError, TypeError) as erro:

        if imagem_salva:
            excluir_arquivo_imagem(imagem_salva)

        return jsonify({
            "mensagem": str(erro) or "Informações inválidas."
        }), 400

    except Exception:

        if imagem_salva:
            try:
                excluir_arquivo_imagem(imagem_salva)
            except Exception:
                current_app.logger.exception(
                    "Erro ao remover imagem após falha na edição"
                )

        current_app.logger.exception("Erro ao editar produto")

        return jsonify({
            "mensagem": "Erro ao atualizar produto."
        }), 500


@empresa_bp.route("/excluir-produto-servico/<int:id>", methods=["DELETE"])
@verificar_tipo("empresa")
def excluir_produto_servico(id):

    if not session.get("id_empresa"):
        return jsonify({"mensagem": "Você precisa estar conectado."}), 401

    if not usuario_empresa_associada():
        return jsonify({
            "mensagem": "Somente empresas associadas podem excluir produtos e serviços."
        }), 403

    if not session.get("gerenciar_produtos_servicos"):
        return jsonify({"mensagem": "Você não tem permissão para excluir produtos."}), 403

    garantir_colunas_produtos(db)

    try:

        produto = db.execute_query("""
            SELECT id, imagem
            FROM produtos_servicos
            WHERE id = ? AND id_empresa = ?
        """, id, session["id_empresa"])

        if not produto:
            return jsonify({"mensagem": "Produto não encontrado."}), 404

        imagem = produto[0]["imagem"]

        db.execute_non_query(
            "DELETE FROM produtos_servicos WHERE id = ? AND id_empresa = ?",
            id,
            session["id_empresa"]
        )

        if imagem:
            excluir_arquivo_imagem(imagem)

        excluir_arquivo_imagem(f"produtos-servicos-{id}.png")

        return jsonify({
            "mensagem": "Produto excluído com sucesso."
        }), 200

    except Exception:

        current_app.logger.exception("Erro ao excluir produto")

        return jsonify({
            "mensagem": "Erro ao excluir produto."
        }), 500


@empresa_bp.route("/api-checar-associacao/<cnpj>")
@verificar_tipo("empresa")
def api_checar_associacao(cnpj):

    return jsonify(cnpj_associado(cnpj))
