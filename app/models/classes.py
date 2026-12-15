class Admin():
    def __init__(self):
        self.id = 0
        self.nome = 0
        self.senha = 0
        self.gerenciar_empresas = 0
        self.gerenciar_associacoes = 0
        self.ver_estatisticas_gerais = 0
        self.ver_relatorios = 0
        self.publicar_eventos = 0
        self.gerenciar_eventos = 0

class Empresa():
    def __init__(self):
        self.id = 0
        self.nome_fantasia = ""
        self.razao_social = ""
        self.cnpj = ""
        self.data_criacao = ""
        self.email1 = ""
        self.email2 = ""
        self.email3 = ""
        self.telefone1 = ""
        self.preferencia_contato1 = ""
        self.nome_contato1 = ""
        self.telefone2 = ""
        self.preferencia_contato2 = ""
        self.nome_contato2 = ""
        self.telefone3 = ""
        self.preferencia_contato3 = ""
        self.nome_contato3 = ""
        self.categorias = ""
        self.nome_drmd = ""
        self.associada = 0
        self.buscadora = 0
        self.fornecedora = 0
        self.total_acessos = 0
        self.total_conexoes = 0
        self.total_parcerias = 0

class Usuario():
    def __init__(self):
        self.id = 0
        self.nome = ""
        self.cnpj = ""
        self.senha = ""
        self.adicionar_usuarios = 0
        self.gerenciar_usuarios = 0
        self.editar_perfil = 0
        self.ver_dados_estatisticos = 0
        self.ver_relatorios = 0
        self.adicionar_produtos_servicos = 0
        self.gerenciar_produtos_servicos = 0
        self.fazer_conexoes = 0
        self.fechar_parcerias = 0