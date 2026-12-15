10/11 - Ícones e avanço no login/cadastro

- Ícones principais prontos
- Favicon pronto

PARA FAZER:

- Processamento de dados nas rotas básicas

==============================================

18/11 - Sistemas de login/cadastro e session

- Cadastro de empresa, usuário, admin e login completamente prontos

PARA FAZER:

- Testar as rotas
- Criar o Admin Zero

==============================================

19/11 - Teste de session, busca de dados e esqueleto das principais

- Mostrar/Esconder aplicado
- Imagens aplicadas
- Tabela produtos_servicos criada

PARA FAZER:

- Testar tudo (login, session, cadastros de usuários)
- Testar as imagens
- Fazer a lógica de color theme
- Fazer esqueleto das principais

==============================================

25/11 - Testes, porte PWA, ícones e front-end

- helpers.py finalizado
- Porte PWA pronto

PARA FAZER: 

- Testar o popup PWA
- Testar o Porte PWA

==============================================

04/12 - Reparo das mensagens flask, testes básicos e estilização

- Corrigido o erro em que mensagens flask não apareciam por conta do arquivo sw.js
- Página painel.html feita, refinada e recebendo dados reais do banco

PARA FAZER: 

- Eventos
- Testar as rotas de empresa
- Parcerias
- Aplicar download em pdf do painel de dados

==============================================

05/12 - Testes gerais, refinamento de estilização, página Eventos, navbar sem cor e outros ajustes.

- Navbar consertada
- Botões da navbar implementados
- Ícones nas mensaegens flash implementados

PARA FAZER: 

- CSS não carrega na página de login
- Ícone falhando às vezes
- Corrigir as animações das mensagens flash (não funcionam)
- Implementar expiração de sessão direito
- Aplicar download em pdf do painel de dados
- Aplicar imagens nos eventos

ERROS:

- *preferencia-contato é um select (consertar tanto no cadastro quanto no editar perfil)*
- *categorias são tags*
- *ícones, não caracteres*
- *FormatarTelefone()*
- *Front-End*
- *Responsividade*
- *verificar cpnj*
- *data de criação da empresa não pode passar de hoje?*

==============================================

08/12 - Revisão geral: CSS unificado, repaginada leve, correção de erros e lacunas.

CSS
- Todo o CSS interno (<style> e style="") movido para static/css/global.css; nenhum template tem CSS embutido.
- CSS não usado removido (restos de feed/hero/cadastro-layout, abas antigas, seletores sem uso nos templates).
- Cores dos templates trocadas por variáveis do :root (contraste corrigido: texto claro em fundo escuro, sem cinza claro/branco sobre branco).
- Estilos do editar-perfil agora escopados em .editar-perfil; login e cadastros ganharam card, botões e checkboxes no tamanho certo.
- Menu da navbar cabe no celular; painel do admin com impressão limpa (botão Exportar PDF usa window.print()).
- Animação de saída das mensagens flash corrigida (.alerta.is-leaving + flashSaida).

CORRIGIDO (do DEVLOG)
- formatarTelefone(): reescrita ((11) 3456-7890 e (11) 98765-4321), aplicada no cadastro e no editar perfil.
- Rota /icone: normaliza o nome, bloqueia caminhos inválidos e usa ícone neutro se o arquivo não existir.
- preferencia-contato agora é select (Ligação, WhatsApp, Ambos) no cadastro e no editar perfil; exibida de forma legível no perfil e no explorar, com links tel: e WhatsApp.
- Categorias são tags (lista fixa em checkboxes, exibidas como etiquetas).
- Ícones SVG no lugar de caracteres.
- CNPJ validado (numérico e alfanumérico); data de criação não pode ser futura.
- Expiração de sessão: 30 min deslizantes; polling não renova; telas tratam sessão expirada.
- CSS da página de login carregando.

CORRIGIDO (revisão do código)
- /editar-perfil, /cadastro-usuario e /cadastro-admin davam erro 500.
- Login só por CNPJ + senha: agora confere todos os usuários do CNPJ, senhas com hash, senha única por empresa/admin.
- Permissões com nomes consistentes (checkboxes) e verificadas nas rotas.
- Exclusão de evento (POST/DELETE), aceite de parceria contabilizando total_parcerias, edição de produto sem apagar imagem de produto homônimo.
- Painel admin: nomes no lugar de IDs, valores em R$, coluna de acessos, aba de associadas.
- Chamada inexistente ChecarAssociação() removida do login; fences de markdown removidos de admins/produtos-servicos.html.

PARA FAZER:

- Aplicar imagens nos eventos
- Proteção CSRF nos formulários
- Rota admin.produto_servico (detalhe) sem link na interface
- Há CNPJs/usuários duplicados no banco de exemplo (senhas iguais no mesmo CNPJ não conseguem logar em contas diferentes)
- validate-docbr deixou de ser usado (validação própria); pode sair do requirements.txt
