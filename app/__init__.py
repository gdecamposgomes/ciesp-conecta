import os
from datetime import timedelta
from flask import Flask, g, request, render_template
from flask.sessions import SecureCookieSessionInterface
from dotenv import load_dotenv
from .models.database import Database
from .utils import (
    CATEGORIAS_EMPRESA,
    formatar_categoria,
    formatar_cnpj,
    lista_de_categorias,
    rotulo_preferencia_contato,
    telefone_para_link
)

load_dotenv()
db = Database()

# Tempo sem atividade até a sessão expirar.
SESSAO_MINUTOS = 30

# Rotas consultadas sozinhas pela página (a cada 30 s). Elas não devem
# renovar a sessão, senão uma aba esquecida aberta nunca deixaria a sessão expirar.
ENDPOINTS_SEM_RENOVACAO = {
    "geral.api_notificacoes",
    "geral.api_status_associacao",
}


class SessaoComExpiracao(SecureCookieSessionInterface):
    def should_set_cookie(self, app, session):
        if request.endpoint in ENDPOINTS_SEM_RENOVACAO and not session.modified:
            return False

        return super().should_set_cookie(app, session)


def create_app():
    app = Flask(__name__)

    BASE_DIR = os.path.abspath(os.path.dirname(__file__))
    UPLOAD_FOLDER = os.path.join(
        BASE_DIR,
        'static',
        'uploads'
    )

    app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
    app.config['MAX_CONTENT_LENGTH'] = 8 * 1024 * 1024
    app.config['SESSION_COOKIE_HTTPONLY'] = True
    app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
    app.permanent_session_lifetime = timedelta(minutes=SESSAO_MINUTOS)
    app.session_interface = SessaoComExpiracao()

    app.secret_key = os.environ.get('SECRET_KEY') or os.urandom(32).hex()

    if not os.path.exists(UPLOAD_FOLDER):
        os.makedirs(UPLOAD_FOLDER)

    @app.errorhandler(404)
    def erro_404(e):
        return render_template("404.html"), 404

    @app.errorhandler(413)
    def arquivo_grande(e):
        from flask import flash, jsonify, redirect

        mensagem = "O arquivo enviado é grande demais (máximo de 5 MB por imagem)."

        if request.accept_mimetypes.best == "application/json" or request.method in ("PUT", "DELETE"):
            return jsonify({"mensagem": mensagem}), 413

        flash(mensagem, "erro")
        return redirect(request.referrer or "/")

    @app.after_request
    def cabecalhos_de_seguranca(resposta):
        resposta.headers.setdefault("X-Content-Type-Options", "nosniff")
        resposta.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        resposta.headers.setdefault("Referrer-Policy", "same-origin")
        return resposta

    @app.teardown_appcontext
    def close_connection(exception):
        db_conn = g.pop('db', None)

        if db_conn is not None:
            db_conn.close()

    @app.context_processor
    def dados_para_templates():
        return {"categorias_empresa": CATEGORIAS_EMPRESA}

    app.add_template_filter(rotulo_preferencia_contato, "preferencia_contato")
    app.add_template_filter(formatar_cnpj, "cnpj")
    app.add_template_filter(telefone_para_link, "telefone_link")
    app.add_template_filter(formatar_categoria, "categoria")
    app.add_template_filter(lista_de_categorias, "tags")

    with app.app_context():
        db.init_db()

    from app.controllers.geral import geral_bp
    from app.controllers.admin import admin_bp
    from app.controllers.empresa import empresa_bp

    app.register_blueprint(geral_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(empresa_bp)

    return app
