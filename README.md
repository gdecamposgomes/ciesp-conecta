# CIESP Conecta

Plataforma web para facilitar o networking B2B entre as empresas associadas ao CIESP. Foi desenvolvida como TCC em equipe no SENAI, atendendo a uma demanda real do CIESP.

O CIESP Conecta era um simples PDF com informações das empresas associadas. Nós o modernizamos e o convertemos em uma plataforma dinâmica, onde as empresas mantêm o próprio perfil, divulgam produtos e serviços, encontram outras empresas, se conectam e fecham parcerias.

## Visão geral

O sistema tem dois perfis de acesso, cada um com sua própria área após o login:

- **Empresa**: cada empresa cadastra seu perfil e pode ter vários usuários, com permissões individuais. Explora outras empresas e produtos/serviços, registra conexões, propõe e responde parcerias e acompanha tudo por notificações.
- **Administrador (CIESP)**: gerencia as empresas, acompanha estatísticas gerais no painel, publica eventos e controla as permissões dos administradores.

O login das empresas é feito por **CNPJ + senha**. O acesso dos administradores usa o login `CIESPCONECTA` e a senha do administrador.

## Principais funcionalidades

- Cadastro de empresa com validação do CNPJ (numérico e alfanumérico) pelos dígitos verificadores e checagem automática na lista de CNPJs associados ao CIESP.
- Atuação de cada empresa associada como **buscadora**, **fornecedora** ou ambas.
- Vários usuários por empresa, com permissões granulares (adicionar e gerenciar usuários, editar perfil, ver estatísticas e relatórios, gerenciar produtos e serviços, fazer conexões e fechar parcerias).
- Perfil da empresa com categorias de atuação (lista fixa em formato de tags), até 3 e-mails e 3 telefones, preferência de contato (ligação, WhatsApp ou ambos) e imagem.
- Catálogo de produtos e serviços com imagem, preço, unidade de medida, estoque e tags. Só empresas associadas publicam; as demais têm acesso de consulta.
- Página **Explorar** com busca por empresas e por produtos/serviços.
- **Conexões** entre empresas, que geram notificação para a empresa contatada.
- **Parcerias** entre fornecedor e cliente, com fluxo de status: `Pendente`, `Aceita`, `Recusada`, `Cancelada` e `Fechada`, e notificações a cada etapa.
- Notificações dentro da plataforma, atualizadas automaticamente a cada 30 segundos.
- **Eventos** publicados pelo CIESP, com aviso para todas as empresas ativas.
- Painel administrativo com estatísticas, valores em R$, acessos, conexões, parcerias, empresas associadas e exportação para PDF.
- Aplicativo instalável (**PWA**), com manifesto, service worker e ícones.
- Tema claro e escuro, que acompanha o navegador ou pode ser escolhido manualmente.
- Interface responsiva, com validação de imagens enviadas (PNG, JPG ou WEBP de até 5 MB).
- Segurança: senhas com hash (`werkzeug.security`), sessão que expira após 30 minutos sem atividade, cookies `HttpOnly`/`SameSite` e cabeçalhos HTTP de proteção.

## Estrutura do projeto

```
CIESPConecta/
├── run.py                       # ponto de entrada da aplicação
├── helpers.py                   # utilitário de terminal (limpeza de pastas e geração de hash de senha)
├── requirements.txt             # dependências Python
└── app/
    ├── __init__.py              # factory da aplicação (create_app), sessão e cabeçalhos de segurança
    ├── utils.py                 # validação de CNPJ, senhas, categorias, imagens e decorators de acesso
    ├── notificacoes.py          # criação e envio de notificações
    ├── models/
    │   ├── database.py          # conexão SQLite, criação das tabelas e dados iniciais
    │   └── classes.py           # classes de domínio
    ├── controllers/
    │   ├── geral.py             # login, explorar, conexões, eventos, tema e APIs JSON
    │   ├── empresa.py           # cadastro, perfil, usuários, produtos/serviços e parcerias
    │   └── admin.py             # painel, empresas, eventos e administradores
    ├── static/                  # CSS, ícones, logos, uploads, manifest e service worker
    └── templates/               # páginas Jinja2 (admins/, empresas/ e páginas comuns)
```

## Tecnologias utilizadas

- [Python 3](https://www.python.org/) + [Flask 3](https://flask.palletsprojects.com/)
- [SQLite](https://www.sqlite.org/) (módulo `sqlite3` do Python)
- [Werkzeug](https://werkzeug.palletsprojects.com/) para hash de senhas
- [python-dotenv](https://pypi.org/project/python-dotenv/) para variáveis de ambiente
- Jinja2, HTML, CSS e JavaScript puro no front-end
- PWA (Web App Manifest e Service Worker)

## Como executar localmente

### Pré-requisitos

- Python 3.10 ou superior

### Passo a passo

1. Clone o repositório e acesse a pasta do projeto:
   ```bash
   git clone <url-do-repositorio>
   cd CIESPConecta
   ```
2. Crie e ative um ambiente virtual:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate   # Windows
   ```
3. Instale as dependências:
   ```bash
   pip install -r requirements.txt
   ```
4. (Opcional) Crie um arquivo `.env` na raiz do projeto com a chave secreta da aplicação:
   ```
   SECRET_KEY=troque-por-uma-chave-secreta-longa
   ```
5. Inicie a aplicação:
   ```bash
   python run.py
   ```
6. Acesse `http://localhost:5000` no navegador.

> Se `SECRET_KEY` não for definida, o sistema gera uma chave aleatória a cada execução e as sessões são encerradas ao reiniciar o servidor. Em produção, sempre defina a sua.

O banco de dados SQLite (`app/models/database.db`) e todas as tabelas são criados automaticamente na primeira execução, junto com os dados iniciais:

- a lista de CNPJs de empresas associadas ao CIESP;
- uma empresa de teste, com CNPJ `11.222.333/0001-81` e um usuário de teste;
- um administrador de teste;
- alguns eventos de exemplo.

### Contas de teste

| Perfil | Login | Senha |
| --- | --- | --- |
| Empresa (usuário de teste) | CNPJ `11.222.333/0001-81` | `123` |
| Administrador | `CIESPCONECTA` | `123` |

> **Troque (ou remova) essas contas de teste antes de colocar o sistema em uso real.**

## Créditos

Projeto de conclusão de curso (TCC) desenvolvido em equipe no SENAI Rio Claro, a pedido do CIESP.

**Equipe:** Gabriella dos Santos França • Guilherme de Campos Gomes • Guilherme de Oliveira Pereira • Henrique Franco de Paula • Kauã Vinicius Silveira de Lima • Lucas Raimundo • Luiz Gabriel da Silva Santos
**Orientação:** Daniel Felipe Cerri e Eduardo Jorge
