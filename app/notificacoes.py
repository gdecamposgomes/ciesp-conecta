from .models.database import Database


db = Database()


def garantir_tabela_notificacoes():
    """
    Cria a tabela de notificações e os índices necessários.
    """

    db.execute_non_query("""
        CREATE TABLE IF NOT EXISTS notificacoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            id_empresa INTEGER NOT NULL,
            id_empresa_origem INTEGER,
            id_usuario_origem INTEGER,
            tipo TEXT NOT NULL,
            titulo TEXT NOT NULL,
            mensagem TEXT NOT NULL,
            link TEXT,
            lida INTEGER NOT NULL DEFAULT 0,
            data_criacao DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (id_empresa)
                REFERENCES empresas(id)
                ON DELETE CASCADE,

            FOREIGN KEY (id_empresa_origem)
                REFERENCES empresas(id)
                ON DELETE SET NULL,

            FOREIGN KEY (id_usuario_origem)
                REFERENCES usuarios(id)
                ON DELETE SET NULL
        )
    """)

    db.execute_non_query("""
        CREATE INDEX IF NOT EXISTS idx_notificacoes_empresa
        ON notificacoes(id_empresa)
    """)

    db.execute_non_query("""
        CREATE INDEX IF NOT EXISTS idx_notificacoes_nao_lidas
        ON notificacoes(id_empresa, lida)
    """)

    db.execute_non_query("""
        CREATE INDEX IF NOT EXISTS idx_notificacoes_data
        ON notificacoes(data_criacao)
    """)


def criar_notificacao(
    id_empresa,
    tipo,
    titulo,
    mensagem,
    link=None,
    id_empresa_origem=None,
    id_usuario_origem=None
):
    """
    Cria uma notificação para a empresa destinatária.
    """

    if not id_empresa:
        return False

    garantir_tabela_notificacoes()

    db.execute_non_query("""
        INSERT INTO notificacoes (
            id_empresa,
            id_empresa_origem,
            id_usuario_origem,
            tipo,
            titulo,
            mensagem,
            link
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """,
        id_empresa,
        id_empresa_origem,
        id_usuario_origem,
        tipo,
        titulo,
        mensagem,
        link
    )

    return True


def notificar_empresas_ativas(titulo, mensagem, link=None):
    """
    Envia uma notificação para todas as empresas ativas.
    """

    garantir_tabela_notificacoes()

    empresas = db.execute_query("""
        SELECT id
        FROM empresas
        WHERE LOWER(TRIM(status)) = 'ativo'
    """)

    if not empresas:
        return 0

    quantidade = 0

    for empresa in empresas:
        criar_notificacao(
            id_empresa=empresa["id"],
            tipo="evento",
            titulo=titulo,
            mensagem=mensagem,
            link=link
        )

        quantidade += 1

    return quantidade