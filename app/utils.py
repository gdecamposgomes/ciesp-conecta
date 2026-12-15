import hmac
import os
import re
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from flask import redirect, url_for, flash, session, request, current_app, send_from_directory
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from .models.database import Database

load_dotenv()

db = Database()


def registrar_interacao(id_empresa, id_produto=None):
    if not usuario_logado() or not session.get("id_empresa") or not id_empresa:
        return False

    if int(id_empresa) == int(session["id_empresa"]):
        return False

    db.execute_non_query("""
        INSERT INTO interacoes (id_empresa, id_produto, id_usuario, tipo_interacao)
        VALUES (?, ?, ?, 'conexao')
    """, id_empresa, id_produto, session["id_usuario"])

    db.execute_non_query("""
        UPDATE empresas
        SET total_conexoes = COALESCE(total_conexoes, 0) + 1,
            total_acessos = COALESCE(total_acessos, 0) + 1
        WHERE id = ?
    """, id_empresa)

    return True


def texto_simples(valor):
    return valor if valor is not None else ""


def formatar_data(data):
    if not data:
        return ""
    if isinstance(data, date):
        return data.strftime("%d/%m/%Y")
    try:
        ano, mes, dia = data.split("-")
        return f"{dia}/{mes}/{ano}"
    except (ValueError, AttributeError):
        return str(data)


def normalizar_cnpj(documento):
    """Remove pontuação e deixa o CNPJ em maiúsculas (aceita o formato alfanumérico)."""
    return "".join(c for c in str(documento or "").upper() if c.isalnum())


def formatar_cnpj(documento):
    """Devolve o CNPJ no formato 00.000.000/0000-00 (ou o texto original se não tiver 14 caracteres)."""
    c = normalizar_cnpj(documento)

    if len(c) != 14:
        return str(documento or "").strip()

    return f"{c[:2]}.{c[2:5]}.{c[5:8]}/{c[8:12]}-{c[12:]}"


def validar_documento(documento):
    """
    Valida o CNPJ pelos dígitos verificadores (módulo 11).
    Funciona com o CNPJ numérico e com o alfanumérico (valor = código ASCII - 48).
    """
    doc = normalizar_cnpj(documento)

    if len(doc) != 14 or not doc[12:].isdigit():
        return False, "CNPJ inválido."

    if doc.isdigit() and len(set(doc)) == 1:
        return False, "CNPJ inválido."

    valores = [ord(c) - 48 for c in doc]

    def digito(base, pesos):
        soma = sum(v * p for v, p in zip(base, pesos))
        resto = soma % 11
        return 0 if resto < 2 else 11 - resto

    pesos1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    pesos2 = [6] + pesos1

    d1 = digito(valores[:12], pesos1)
    d2 = digito(valores[:12] + [d1], pesos2)

    if valores[12] == d1 and valores[13] == d2:
        return True, "CNPJ válido!"

    return False, "CNPJ inválido."


def cnpj_associado(cnpj):
    """Indica se o CNPJ consta na lista de empresas associadas ao CIESP (ignora pontuação)."""
    normalizado = normalizar_cnpj(cnpj)

    if not normalizado:
        return False

    resultado = db.execute_query("""
        SELECT 1
        FROM cnpjs_associados
        WHERE REPLACE(REPLACE(REPLACE(UPPER(cnpj), '.', ''), '/', ''), '-', '') = ?
        LIMIT 1
    """, normalizado)

    return bool(resultado)


# =========================================================
# SENHAS
# =========================================================

def gerar_hash_senha(senha):
    return generate_password_hash(senha)


def senha_confere(armazenada, informada):
    """Compara a senha informada com o hash salvo (aceita senha antiga em texto puro)."""
    if not armazenada or informada is None:
        return False

    if str(armazenada).startswith(("scrypt:", "pbkdf2:")):
        return check_password_hash(armazenada, informada)

    return hmac.compare_digest(str(armazenada), str(informada))


def senha_ja_usada_na_empresa(id_empresa, senha, ignorar_usuario=None):
    """
    O login é feito por CNPJ + senha, então dois usuários da mesma empresa
    não podem ter a mesma senha (o sistema não saberia quem está entrando).
    """
    usuarios = db.execute_query(
        "SELECT id, senha FROM usuarios WHERE id_empresa = ?",
        id_empresa
    )

    for usuario in usuarios:
        if ignorar_usuario and int(usuario["id"]) == int(ignorar_usuario):
            continue

        if senha_confere(usuario["senha"], senha):
            return True

    return False


# =========================================================
# VALIDAÇÕES DE CAMPOS
# =========================================================

REGEX_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]{2,}$")


def email_valido(email):
    return bool(email) and len(email) <= 254 and bool(REGEX_EMAIL.match(email))


def telefone_valido(telefone):
    numeros = "".join(filter(str.isdigit, str(telefone or "")))
    return 10 <= len(numeros) <= 11


def preferencia_contato_valida(valor):
    return valor in PREFERENCIAS_CONTATO


PREFERENCIAS_CONTATO = {
    "ligacao": "Ligação",
    "whatsapp": "WhatsApp",
    "ambos": "Ligação e WhatsApp",
}


def rotulo_preferencia_contato(valor):
    return PREFERENCIAS_CONTATO.get(str(valor or "").strip().lower(), valor or "")


def telefone_para_link(telefone):
    """Somente dígitos, para usar em tel: e wa.me (acrescenta o código do Brasil)."""
    numeros = "".join(filter(str.isdigit, str(telefone or "")))

    if len(numeros) in (10, 11):
        numeros = "55" + numeros

    return numeros


CATEGORIAS_EMPRESA = [
    ("Indústria e manufatura", [
        "Metalúrgica e Metalmecânica", "Automotiva e Autopeças", "Máquinas e Equipamentos",
        "Eletroeletrônica", "Química e Petroquímica", "Plásticos e Borrachas",
        "Têxtil e Confecção", "Calçados e Acessórios", "Alimentos e Bebidas",
        "Cosméticos e Higiene Pessoal", "Farmacêutica e Biotecnologia", "Papel e Celulose",
        "Gráfica e Impressão", "Madeira e Móveis", "Embalagens", "Vidro e Cerâmica",
        "Mineração e Produtos Minerais", "Energia e Geração Elétrica",
    ]),
    ("Construção e infraestrutura", [
        "Construção Civil", "Materiais de Construção", "Engenharia e Projetos",
        "Instalações Industriais e Prediais", "Arquitetura e Urbanismo",
    ]),
    ("Tecnologia e inovação", [
        "Tecnologia da Informação", "Desenvolvimento de Software", "Automação Industrial e Robótica",
        "Telecomunicações", "Eletrônica e Instrumentação", "Pesquisa e Desenvolvimento",
    ]),
    ("Comércio e distribuição", [
        "Comércio em Geral", "Distribuição e Atacado", "Varejo",
        "Importação e Exportação", "Representação Comercial",
    ]),
    ("Serviços empresariais e industriais", [
        "Consultoria Empresarial", "Contabilidade e Gestão Financeira", "Marketing e Comunicação",
        "Recursos Humanos", "Manutenção Industrial", "Terceirização de Serviços",
        "Segurança Patrimonial e do Trabalho", "Limpeza e Conservação",
        "Educação e Treinamento Profissional", "Serviços Jurídicos", "Seguros e Serviços Financeiros",
    ]),
    ("Logística e transporte", [
        "Logística e Armazenagem", "Transporte Rodoviário", "Transporte de Cargas",
        "Mobilidade e Transporte de Pessoas",
    ]),
    ("Agronegócio e meio ambiente", [
        "Agronegócio", "Agricultura", "Pecuária", "Insumos Agrícolas",
        "Meio Ambiente e Sustentabilidade", "Reciclagem e Gestão de Resíduos",
        "Tratamento de Água e Efluentes",
    ]),
    ("Saúde e outros segmentos", [
        "Saúde e Serviços Médicos", "Equipamentos Médicos", "Hospitalar",
        "Pesquisa Científica", "Outros Segmentos",
    ]),
]

def formatar_categoria(texto):
    """Mostra a categoria bonita (dados antigos vinham em minúsculas e com _)."""
    t = str(texto or "").replace("_", " ").strip()

    if t.islower() or t.isupper():
        minusculas = {"e", "de", "da", "do", "das", "dos"}
        palavras = t.lower().split()
        t = " ".join(
            p if (i > 0 and p in minusculas) else p.capitalize()
            for i, p in enumerate(palavras)
        )

    return t


def lista_de_categorias(categorias):
    return [c.strip() for c in str(categorias or "").split(",") if c.strip()]


TODAS_CATEGORIAS = {item for _, itens in CATEGORIAS_EMPRESA for item in itens}


MAX_TAMANHO_IMAGEM = 5 * 1024 * 1024


def validar_imagem_upload(imagem):
    """
    Confere se o arquivo enviado é mesmo uma imagem PNG, JPG ou WEBP de até 5 MB.
    Levanta ValueError com uma mensagem clara quando não for.
    """
    if not imagem or not imagem.filename:
        return

    cabecalho = imagem.stream.read(16)
    imagem.stream.seek(0, os.SEEK_END)
    tamanho = imagem.stream.tell()
    imagem.stream.seek(0)

    if tamanho > MAX_TAMANHO_IMAGEM:
        raise ValueError("A imagem deve ter no máximo 5 MB.")

    eh_png = cabecalho.startswith(b"\x89PNG\r\n\x1a\n")
    eh_jpg = cabecalho.startswith(b"\xff\xd8\xff")
    eh_webp = cabecalho[:4] == b"RIFF" and cabecalho[8:12] == b"WEBP"

    if not (eh_png or eh_jpg or eh_webp):
        raise ValueError("Envie uma imagem PNG, JPG ou WEBP.")


def salvar_imagem_produto_servico(imagem, id):
    if imagem and imagem.filename:
        arquivo = f"produto-servico-{id}.png"

        pasta = os.path.join(
            current_app.config['UPLOAD_FOLDER'],
            'produtos-servicos'
        )

        os.makedirs(pasta, exist_ok=True)

        caminho = os.path.join(pasta, arquivo)

        imagem.save(caminho)

        return arquivo

    return None


def garantir_colunas_produtos(db):
    colunas = db.execute_query(
        "PRAGMA table_info(produtos_servicos)"
    )

    nomes = [coluna["name"] for coluna in colunas]

    if "nome" not in nomes:
        db.execute_non_query("""
            ALTER TABLE produtos_servicos
            ADD COLUMN nome TEXT NOT NULL DEFAULT 'Produto'
        """)

    if "estoque" not in nomes:
        db.execute_non_query("""
            ALTER TABLE produtos_servicos
            ADD COLUMN estoque INTEGER NOT NULL DEFAULT 0
        """)

    if "imagem" not in nomes:
        db.execute_non_query("""
            ALTER TABLE produtos_servicos
            ADD COLUMN imagem TEXT
        """)


def pasta_imagens_produtos():
    pasta = os.path.join(
        current_app.config["UPLOAD_FOLDER"],
        "produtos-servicos"
    )

    os.makedirs(pasta, exist_ok=True)

    return pasta


def excluir_arquivo_imagem(nome_arquivo):
    if not nome_arquivo:
        return

    nome_arquivo = os.path.basename(nome_arquivo)

    pasta = pasta_imagens_produtos()

    caminho = os.path.join(
        pasta,
        nome_arquivo
    )

    if os.path.isfile(caminho):
        os.remove(caminho)


def obter_dados_requisicao():
    if request.form:
        return request.form.to_dict()

    dados = request.get_json(silent=True)

    if isinstance(dados, dict):
        return dados

    return {}


def converter_preco_centavos(valor):
    try:
        preco = Decimal(str(valor).replace(",", "."))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError("Preço inválido.")

    if not preco.is_finite() or preco < 0:
        raise ValueError("O preço deve ser maior ou igual a zero.")

    return int(
        (preco * 100).quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP
        )
    )


def validar_produto(dados):
    nome = texto_simples(dados.get("nome", "")).strip()
    descricao = texto_simples(dados.get("descricao", "")).strip()
    categoria = texto_simples(dados.get("categoria", "")).strip()
    unidade = texto_simples(dados.get("unidade_medida", "")).strip()
    status = texto_simples(dados.get("status", "Ativo")).strip()

    if not nome:
        raise ValueError("Informe o nome do produto.")

    if not descricao:
        raise ValueError("Informe a descrição do produto.")

    if categoria not in ("Produto", "Serviço"):
        raise ValueError("Escolha se o item é um Produto ou um Serviço.")

    if len(nome) > 255:
        raise ValueError("O nome do produto deve ter no máximo 255 caracteres.")

    if len(unidade) > 50:
        raise ValueError("A unidade de cobrança deve ter no máximo 50 caracteres.")

    if not unidade:
        raise ValueError("Informe a unidade de cobrança.")

    if status not in ("Ativo", "Inativo"):
        raise ValueError("Status inválido.")

    preco = converter_preco_centavos(dados.get("preco", ""))

    try:
        estoque = int(dados.get("estoque", 0))
    except (ValueError, TypeError):
        raise ValueError("Estoque inválido.")

    if estoque < 0:
        raise ValueError("O estoque não pode ser negativo.")

    return {
        "nome": nome,
        "descricao": descricao,
        "categoria": categoria,
        "preco": preco,
        "unidade_medida": unidade,
        "estoque": estoque,
        "status": status
    }


def empresa_da_sessao(db):
    id_empresa = session.get("id_empresa")

    if not id_empresa:
        return None

    empresa = db.execute_query(
        "SELECT * FROM empresas WHERE id = ?",
        id_empresa
    )

    if not empresa:
        return None

    return dict(empresa[0])


def usuario_logado():
    return bool(
        session.get("id_usuario")
        and session.get("id_empresa")
    )


def verificar_login(requer_login=True):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            login = 'id_usuario' in session
            if requer_login:
                if not login:
                    flash("Por favor, faça login para acessar esta página.", "aviso")
                    return redirect(url_for('geral.index'))
            else:
                if login:
                    flash("Você já está logado!", "info")
                    if session.get('admin'):
                        return redirect(url_for('admin.painel'))
                    else:
                        return redirect(url_for('geral.explorar'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def exigir_permissao(*permissoes, json=False):
    """
    Bloqueia a rota se o usuário logado não tiver ao menos uma das permissões informadas
    (as permissões são carregadas na sessão no login).
    Com json=True devolve um JSON 403 em vez de redirecionar.
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not any(session.get(p) for p in permissoes):
                mensagem = "Você não tem permissão para realizar essa ação."

                if json:
                    from flask import jsonify
                    return jsonify({"mensagem": mensagem}), 403

                flash(mensagem, "erro")

                if session.get("admin"):
                    return redirect(url_for("admin.painel"))

                return redirect(url_for("geral.explorar"))

            return f(*args, **kwargs)
        return decorated_function
    return decorator


def verificar_tipo(tipo_requerido):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if (tipo_requerido == "empresa" and session.get('admin')) or (tipo_requerido == "admin" and not session.get('admin')):
                flash(f"Você não tem permissão para acessar essa página.", "erro")
                if session.get('admin'):
                    return redirect(url_for('admin.painel'))
                else:
                    return redirect(url_for('geral.explorar'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator