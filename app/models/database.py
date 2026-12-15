import os
import sqlite3
from flask import g
from werkzeug.security import generate_password_hash


class Database():

    def __init__(self):
        # Caminho absoluto: funciona de qualquer pasta em que o app for iniciado.
        self.caminhoBanco = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "database.db"
        )

    def get_conn(self):
        if "db" not in g:
            g.db = sqlite3.connect(self.caminhoBanco)
            g.db.row_factory=sqlite3.Row
        return g.db 
  
    def execute_non_query(self, sql, *params):
        conn = self.get_conn()
        cursor = conn.cursor()
        cursor.execute(sql, params)
        conn.commit()
        return cursor.lastrowid

    def execute_query(self,sql,*params):
        conn = self.get_conn()
        cursor = conn.cursor()
        cursor.execute(sql,params)
        return cursor.fetchall()
    
    def init_db(self):
        self.execute_non_query("""
            CREATE TABLE IF NOT EXISTS admins (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome VARCHAR(255) NOT NULL,
                senha VARCHAR(255) NOT NULL,
                gerenciar_empresas BOOLEAN NOT NULL DEFAULT 0 CHECK (gerenciar_empresas IN (0, 1)),
                registrar_associacoes BOOLEAN NOT NULL DEFAULT 0 CHECK (registrar_associacoes IN (0, 1)),
                ver_estatisticas_gerais BOOLEAN NOT NULL DEFAULT 0 CHECK (ver_estatisticas_gerais IN (0, 1)), 
                ver_relatorios BOOLEAN NOT NULL DEFAULT 0 CHECK (ver_relatorios IN (0, 1)), 
                publicar_eventos BOOLEAN NOT NULL DEFAULT 0 CHECK (publicar_eventos IN (0, 1)), 
                gerenciar_eventos BOOLEAN NOT NULL DEFAULT 0 CHECK (gerenciar_eventos IN (0, 1)), 
                status VARCHAR(7) NOT NULL DEFAULT "Ativo" -- Ativo/Inativo
            )
        """)

        self.execute_non_query("""
            CREATE TABLE IF NOT EXISTS empresas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome_fantasia VARCHAR(255) NOT NULL,
                razao_social VARCHAR(255) NOT NULL,
                cnpj VARCHAR(18) NOT NULL,
                data_criacao DATETIME NOT NULL,               
                email1 VARCHAR(255) NOT NULL, 
                email2 VARCHAR(255), 
                email3 VARCHAR(255),
                telefone1 VARCHAR(255) NOT NULL,
                preferencia_contato1 VARCHAR(8) NOT NULL,
                nome_contato1 VARCHAR(100) NOT NULL,
                telefone2 VARCHAR(255),
                preferencia_contato2 VARCHAR(8),
                nome_contato2 VARCHAR(100),
                telefone3 VARCHAR(255),
                preferencia_contato3 VARCHAR(8),
                nome_contato3 VARCHAR(100),
                categorias TEXT NOT NULL,
                nome_drmd VARCHAR(255) NOT NULL,
                associada BOOLEAN NOT NULL DEFAULT 0 CHECK (associada IN (0, 1)),
                buscadora BOOLEAN NOT NULL DEFAULT 0 CHECK (buscadora IN (0, 1)),
                fornecedora BOOLEAN NOT NULL DEFAULT 0 CHECK (fornecedora IN (0, 1)),
                total_acessos INTEGER DEFAULT 0,
                total_conexoes INTEGER DEFAULT 0,
                total_parcerias INTEGER DEFAULT 0,
                data_registro DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                status VARCHAR(7) NOT NULL DEFAULT "Ativo", -- Ativo/Inativo
                imagem TEXT
            )
        """)

        self.execute_non_query("""
            CREATE TABLE IF NOT EXISTS usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                id_empresa INTEGER NOT NULL,
                cnpj VARCHAR(18) NOT NULL,
                nome VARCHAR(255) NOT NULL,
                senha VARCHAR(255) NOT NULL,
                adicionar_usuarios BOOLEAN NOT NULL DEFAULT 0 CHECK (adicionar_usuarios IN (0, 1)),
                gerenciar_usuarios BOOLEAN NOT NULL DEFAULT 0 CHECK (gerenciar_usuarios IN (0, 1)),
                editar_perfil BOOLEAN NOT NULL DEFAULT 0 CHECK (editar_perfil IN (0, 1)), 
                ver_dados_estatisticos BOOLEAN NOT NULL DEFAULT 0 CHECK (ver_dados_estatisticos IN (0, 1)), 
                ver_relatorios BOOLEAN NOT NULL DEFAULT 0 CHECK (ver_relatorios IN (0, 1)), 
                adicionar_produtos_servicos BOOLEAN NOT NULL DEFAULT 0 CHECK (adicionar_produtos_servicos IN (0, 1)),
                gerenciar_produtos_servicos BOOLEAN NOT NULL DEFAULT 0 CHECK (gerenciar_produtos_servicos IN (0, 1)), 
                fazer_conexoes BOOLEAN NOT NULL DEFAULT 0 CHECK (fazer_conexoes IN (0, 1)), 
                fechar_parcerias BOOLEAN NOT NULL DEFAULT 0 CHECK (fechar_parcerias IN (0, 1)), 
                status VARCHAR(7) NOT NULL DEFAULT "Ativo", -- Ativo/Inativo
                FOREIGN KEY (id_empresa) REFERENCES empresas(id)
            )
        """)

        self.execute_non_query("""
            CREATE TABLE IF NOT EXISTS produtos_servicos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                id_empresa INTEGER NOT NULL,
                preco INTEGER NOT NULL CHECK (preco >= 0), -- Salvo em centavos
                unidade_medida VARCHAR(50), -- Por hora, por dia, por unidade, etc...
                categoria CHAR(7), -- Produto/Serviço
                descricao TEXT NOT NULL,
                tags TEXT NOT NULL,
                status VARCHAR(7) NOT NULL DEFAULT "Ativo", -- Ativo/Inativo
                nome TEXT NOT NULL DEFAULT 'Produto',
                estoque INTEGER NOT NULL DEFAULT 0,
                imagem TEXT,
                FOREIGN KEY (id_empresa) REFERENCES empresas(id)
            )
        """)

        self.execute_non_query("""
            CREATE TABLE IF NOT EXISTS cnpjs_associados (
                cnpj VARCHAR(18) NOT NULL
            )
        """)
        
        self.execute_non_query("""
            CREATE TABLE IF NOT EXISTS parcerias (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
                               
        id_fornecedor INTEGER NOT NULL,
        id_cliente INTEGER NOT NULL,

        valor INTEGER NOT NULL DEFAULT 0,
        produto TEXT NOT NULL,

        status TEXT NOT NULL DEFAULT 'Pendente'
            CHECK (status IN (
                'Pendente',
                'Aceita',
                'Recusada',
                'Cancelada',
                'Fechada'
            )),

        data_criacao DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        data_atualizacao DATETIME,

        FOREIGN KEY (id_fornecedor)
            REFERENCES empresas(id) ON DELETE CASCADE,

        FOREIGN KEY (id_cliente)
            REFERENCES empresas(id) ON DELETE CASCADE,

        CHECK (id_fornecedor != id_cliente)
        );
        """)

        self.execute_non_query("""
            CREATE TABLE IF NOT EXISTS eventos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                titulo VARCHAR(255) NOT NULL,
                texto TEXT NOT NULL
            )
        """)

        self.execute_non_query("""
            CREATE TABLE IF NOT EXISTS parcerias_empresa_historico (
                id INTEGER PRIMARY KEY,
                id_empresa INTEGER NOT NULL,
                id_produto INTEGER,
                id_usuario INTEGER,
                data_interacao DATETIME
            )
        """)

        tabela_interacoes = self.execute_query(
            "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'interacoes'"
        )

        if not tabela_interacoes:
            self.execute_non_query("""
                CREATE TABLE interacoes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    id_empresa INTEGER NOT NULL,
                    id_produto INTEGER,
                    id_usuario INTEGER,
                    tipo_interacao TEXT NOT NULL CHECK (tipo_interacao = 'conexao'),
                    data_interacao DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (id_empresa) REFERENCES empresas(id),
                    FOREIGN KEY (id_produto) REFERENCES produtos_servicos(id),
                    FOREIGN KEY (id_usuario) REFERENCES usuarios(id)
                )
            """)
        else:
            sql_atual = (tabela_interacoes[0]["sql"] or "").lower()

            if "acesso_perfil" in sql_atual or "acesso_produto" in sql_atual or "'parceria'" in sql_atual:
                # Guarda os registros antigos de parceria antes de atualizar a tabela.
                self.execute_non_query("""
                    INSERT OR IGNORE INTO parcerias_empresa_historico
                        (id, id_empresa, id_produto, id_usuario, data_interacao)
                    SELECT id, id_empresa, id_produto, id_usuario, data_interacao
                    FROM interacoes
                    WHERE tipo_interacao = 'parceria'
                """)

                self.execute_non_query("""
                    CREATE TABLE interacoes_nova (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        id_empresa INTEGER NOT NULL,
                        id_produto INTEGER,
                        id_usuario INTEGER,
                        tipo_interacao TEXT NOT NULL CHECK (tipo_interacao = 'conexao'),
                        data_interacao DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (id_empresa) REFERENCES empresas(id),
                        FOREIGN KEY (id_produto) REFERENCES produtos_servicos(id),
                        FOREIGN KEY (id_usuario) REFERENCES usuarios(id)
                    )
                """)

                self.execute_non_query("""
                    INSERT INTO interacoes_nova
                        (id, id_empresa, id_produto, id_usuario, tipo_interacao, data_interacao)
                    SELECT id, id_empresa, id_produto, id_usuario, 'conexao', data_interacao
                    FROM interacoes
                    WHERE tipo_interacao IN ('conexao', 'acesso_perfil', 'acesso_produto')
                """)

                self.execute_non_query("DROP TABLE interacoes")
                self.execute_non_query("ALTER TABLE interacoes_nova RENAME TO interacoes")

        self.execute_non_query("CREATE INDEX IF NOT EXISTS idx_interacoes ON interacoes(id_empresa)")
        self.execute_non_query("CREATE INDEX IF NOT EXISTS idx_interacoes_tipo ON interacoes(id_empresa, tipo_interacao)")
        self.execute_non_query("CREATE INDEX IF NOT EXISTS idx_interacoes_data ON interacoes(data_interacao)")
        self.execute_non_query("CREATE INDEX IF NOT EXISTS idx_interacoes_produto ON interacoes(id_produto)")

        self.execute_non_query("""
            UPDATE empresas
            SET
                total_conexoes = (
                    SELECT COUNT(*) FROM interacoes
                    WHERE interacoes.id_empresa = empresas.id
                ),
                total_acessos = (
                    SELECT COUNT(*) FROM interacoes
                    WHERE interacoes.id_empresa = empresas.id
                )
        """)

        if not self.execute_query("SELECT EXISTS (SELECT 1 FROM cnpjs_associados LIMIT 1) AS possui_registros")[0]['possui_registros']:
            self.execute_non_query("""
                INSERT INTO cnpjs_associados VALUES 
                ('78.860.863/0002-07'),
                ('07.584.456/0001-95'),
                ('07.585.058/0001-93'),
                ('44.066.926/0001-55'),
                ('53.561.619/0004-84'),
                ('12.409.475/0001-15'),
                ('00.747.901/0002-22'),
                ('15.797.607/0001-11'),
                ('01.607.095/0001-79'),
                ('58.516.881/0001-88'),
                ('43.322.510/0001-98'),
                ('07.206.673/0001-41'),
                ('00.001.221/0001-84'),
                ('02.695.844/0001-20'),
                ('07.192.053/0001-09'),
                ('03.789.830/0001-38'),
                ('00.496.586/0001-27'),
                ('16.930.087/0001-36'),
                ('59.679.852/0001-08'),
                ('05.098.616/0001-60'),
                ('53.437.315/0001-67'),
                ('07.591.645/0001-95'),
                ('01.703.119/0001-93'),
                ('04.464.167/0001-64'),
                ('61.999.876/0001-88'),
                ('02.134.334/0001-83'),
                ('66.762.907/0001-04'),
                ('09.272.607/0001-03'),
                ('06.320.724/0001-07'),
                ('04.081.167/0001-85'),
                ('51.378.321/0001-65'),
                ('07.704.914/0001-82'),
                ('13.462.848/0001-84'),
                ('46.039.948/0001-51'),
                ('28.622.744/0001-67'),
                ('28.109.395/0001-84'),
                ('47.340.930/0001-58'),
                ('03.883.788/0001-10'),
                ('44.246.528/0001-10'),
                ('64.840.101/0001-53'),
                ('56.371.214/0001-29'),
                ('03.086.034/0001-39'),
                ('68.099.431/0001-90'),
                ('68.149.228/0001-81'),
                ('08.630.227/0001-22'),
                ('56.369.960/0001-88'),
                ('05.637.287/0001-89'),
                ('72.880.412/0001-74'),
                ('48.173.223/0001-87'),
                ('74.562.745/0001-80'),
                ('04.108.518/0001-02'),
                ('11.134.261/0001-10'),
                ('24.414.873/0001-09'),
                ('47.595.863/0004-65'),
                ('53.235.180/0001-57'),
                ('67.710.244/0001-39'),
                ('04.980.422/0001-21'),
                ('68.306.646/0001-35'),
                ('11.387.458/0001-61'),
                ('56.380.132/0001-40'),
                ('56.373.319/0001-17'),
                ('07.746.693/0002-96'),
                ('04.365.017/0001-01'),
                ('00.364.536/0003-58'),
                ('11.681.265/0001-19'),
                ('51.047.470/0001-41'),
                ('04.058.859/0001-02'),
                ('49.629.777/0001-09'),
                ('56.373.863/0001-69'),
                ('04.681.164/0001-82'),
                ('44.669.141/0001-77'),
                ('22.091.624/0001-02'),
                ('17.897.954/0001-41'),
                ('00.204.447/0001-82'),
                ('04.861.623/0001-00'),
                ('19.738.611/0001-60'),
                ('02.361.730/0001-43'),
                ('47.003.579/0001-00'),
                ('04.169.543/0001-98'),
                ('40.021.197/0001-60'),
                ('08.788.247/0001-26'),
                ('00.638.390/0001-20'),
                ('62.647.052/0002-92'),
                ('07.811.754/0001-70'),
                ('33.416.485/0001-58'),
                ('96.221.767/0002-09'),
                ('48.825.202/0001-07'),
                ('56.370.364/0001-18'),
                ('74.537.606/0001-05'),
                ('08.944.648/0001-28'),
                ('06.955.949/0001-21'),
                ('67.394.759/0001-77'),
                ('58.193.483/0001-78'),
                ('55.120.521/0001-74'),
                ('07.014.229/0001-24'),
                ('57.580.508/0001-23'),
                ('35.055.925/0001-14'),
                ('04.480.563/0001-85'),
                ('03.591.222/0001-14'),
                ('52.287.497/0001-74'),
                ('60.823.879/0001-01'),
                ('69.308.518/0001-93'),
                ('83.636.019/0013-90'),
                ('96.283.452/0003-69'),
                ('08.862.530/0011-22'),
                ('96.472.444/0001-07'),
                ('09.123.223/0001-10'),
                ('04.658.640/0001-44'),
                ('06.107.573/0001-03'),
                ('11.231.433/0001-74'),
                ('02.949.355/0001-57'),
                ('52.953.122/0001-04'),
                ('01.025.974/0001-92'),
                ('16.868.520/0001-50'),
                ('13.258.361/0001-84'),
                ('59.105.999/0003-48'),
                ('67.469.395/0003-09'),
                ('03.647.479/0001-40'),
                ('64.700.735/0002-91'),
                ('01.325.023/0001-39'),
                ('48.172.464/0002-92'),
                ('56.883.820/0002-04'),
                ('55.254.825/0002-05'),
                ('56.415.979/0004-66'),
                ('21.227.734/0001-88'),
                ('45.225.973/0001-67'),
                ('35.145.357/0001-42'),
                ('16.883.398/0002-72'),
                ('07.392.082/0001-06'),
                ('01.519.274/0001-54'),
                ('56.369.960/0003-40'),
                ('55.981.351/0005-46'),
                ('01.359.916/0002-86'),
                ('67.855.585/0002-83'),
                ('44.214.708/0001-10'),
                ('18.493.506/0001-45'),
                ('03.102.205/0003-38'),
                ('20.251.967/0001-53'),
                ('16.930.087/0003-06'),
                ('52.145.351/0001-94'),
                ('03.897.397/0001-54'),
                ('48.698.540/0001-17'),
                ('58.146.553/0001-37'),
                ('54.215.928/0001-12'),
                ('28.788.869/0001-61'),
                ('03.939.426/0001-01'),
                ('16.685.196/0003-05'),
                ('23.271.275/0001-65'),
                ('36.319.915/0001-01'),
                ('52.361.641/0001-75'),
                ('40.417.855/0001-37'),
                ('35.830.570/0001-93'),
                ('63.119.248/0001-96'),
                ('57.309.090/0001-14'),
                ('20.845.366/0001-79'),
                ('04.638.981/0001-58'),
                ('46.198.979/0001-55'),
                ('61.068.378/0001-11'),
                ('59.800.558/0001-02'),
                ('55.352.546/0001-01'),
                ('12.553.454/0001-79'),
                ('21.425.056/0001-68'),
                ('58.228.170/0001-08'),
                ('34.227.106/0001-44'),
                ('28.435.376/0002-29'),
                ('61.805.340/0001-84'),
                ('17.497.257/0001-01')
            """)

        if not self.execute_query("SELECT EXISTS (SELECT 1 FROM empresas LIMIT 1) AS possui_registros")[0]['possui_registros']:
            self.execute_non_query(
                "INSERT INTO empresas (nome_fantasia, razao_social, cnpj, data_criacao, email1, telefone1, preferencia_contato1, nome_contato1, categorias, nome_drmd, associada, buscadora, fornecedora) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                'Empresa Teste', 'EMPRESA TESTE LTDA.', '11.222.333/0001-81', '2026-12-02', 'empresateste@teste.com', '(11) 99999-9999', 'ambos', 'João', 'Teste,Usuário Zero', 'Rio Claro', 1, 1, 1
            )   
            
            self.execute_non_query("INSERT INTO cnpjs_associados (cnpj) VALUES ('11.222.333/0001-81')")

        if not self.execute_query("SELECT EXISTS (SELECT 1 FROM usuarios LIMIT 1) AS possui_registros")[0]['possui_registros']:
            self.execute_non_query("""
                INSERT INTO usuarios (id_empresa, cnpj, nome, senha, adicionar_usuarios, gerenciar_usuarios, editar_perfil, ver_dados_estatisticos, ver_relatorios, adicionar_produtos_servicos, gerenciar_produtos_servicos, fazer_conexoes, fechar_parcerias) VALUES 
                (1, '11.222.333/0001-81', 'Maria Santos', ?, 1, 1, 1, 1, 1, 1, 1, 1, 1)
            """, generate_password_hash('123'))    

        if not self.execute_query("SELECT EXISTS (SELECT 1 FROM admins LIMIT 1) AS possui_registros")[0]['possui_registros']:
            self.execute_non_query("""
                INSERT INTO admins (nome, senha, gerenciar_empresas, registrar_associacoes, ver_estatisticas_gerais, ver_relatorios, publicar_eventos, gerenciar_eventos) VALUES 
                ('João da Silva', '123', 1, 1, 1, 1, 1, 1)
            """, generate_password_hash('123'))

        if not self.execute_query("SELECT EXISTS (SELECT 1 FROM eventos LIMIT 1) AS possui_registros")[0]['possui_registros']:
            self.execute_non_query("""
                INSERT INTO eventos (titulo,texto) VALUES
                ('Bem-vindo ao CIESP Conecta', 'O CIESP Conecta chegou para aproximar quem compra de quem vende dentro da nossa rede de indústrias. Aqui você cadastra sua empresa, divulga seus produtos e serviços e encontra novos parceiros em poucos cliques.
                Explore o catálogo, conecte-se com outras empresas e acompanhe as novidades nesta página. Boas conexões e bons negócios!'),
                ('Rodada de Negócios: indústria e fornecedores', 'Está aberta a programação da nossa Rodada de Negócios, um encontro pensado para colocar indústrias e fornecedores frente a frente, em reuniões rápidas e objetivas.
                Prepare o perfil da sua empresa, atualize seus produtos e serviços e deixe seus contatos em dia. Quem tem o cadastro completo aparece melhor nas buscas e fecha mais parcerias.'),
                ('Workshop: como vender mais pela plataforma', 'Vamos mostrar na prática como destacar sua empresa no CIESP Conecta: fotos que chamam atenção, descrições claras e preços bem informados fazem toda a diferença.
                O workshop é gratuito para empresas cadastradas e terá um momento de perguntas ao final. Leve suas dúvidas e saia com um plano simples para aumentar suas conexões.'),
                ('Manutenção programada da plataforma', 'No próximo domingo, de madrugada, o CIESP Conecta passará por uma manutenção para melhorar a velocidade e a segurança do sistema.
                Durante esse período o acesso poderá ficar indisponível por alguns minutos. Pedimos desculpas pelo transtorno e agradecemos a compreensão de todos.'),
                ('Novas empresas associadas', 'Damos as boas-vindas às empresas que acabam de se associar à nossa rede! Com a chegada delas, ampliamos a variedade de produtos e serviços disponíveis para você.
                Aproveite para conhecer os novos perfis na área Explorar e descobrir fornecedores e clientes em potencial para o seu negócio.'),
                ('Dica da semana: mantenha seu perfil atualizado', 'Empresas com telefone, e-mail e categorias atualizados recebem muito mais contatos. Reserve alguns minutos para revisar o seu perfil e conferir se as informações ainda estão corretas.
                Já cadastrou todos os seus produtos e serviços? Itens com foto e descrição completa despertam mais interesse e geram conversas melhores.'),
                ('Feira Industrial: garanta seu lugar', 'As inscrições para a nossa Feira Industrial estão abertas. Será uma ótima oportunidade para apresentar sua empresa, mostrar novidades e criar relacionamentos presenciais com outros associados.
                Fique de olho nesta página: em breve divulgaremos data, local e programação completa.')
            """)

        self.criptografar_senhas_antigas()

    def criptografar_senhas_antigas(self):
        """
        Senhas gravadas em texto puro (versões antigas do banco) são convertidas
        em hash na primeira execução. Quem já está criptografado não é alterado.
        """
        for tabela in ("usuarios", "admins"):
            linhas = self.execute_query(f"SELECT id, senha FROM {tabela}")

            for linha in linhas:
                senha = linha["senha"] or ""

                if senha.startswith(("scrypt:", "pbkdf2:")):
                    continue

                self.execute_non_query(
                    f"UPDATE {tabela} SET senha = ? WHERE id = ?",
                    generate_password_hash(senha),
                    linha["id"]
                )
