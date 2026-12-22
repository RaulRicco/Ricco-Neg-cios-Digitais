# Ricco Negócios Digitais — Claude Code OS

## O que é esse workspace

Workspace principal de Raul (Ricco Negócios Digitais) — gestão de tráfego pago e marketing digital com foco em comércio local. Usado para agilizar entregas de campanhas, propostas, conteúdo e automações para múltiplos clientes.

**Estrutura de pastas:**
- `clientes/` — uma pasta por cliente com briefing e proposta
- `clientes/_modelo-cliente/` — template base para novos clientes
- `conteudo/` — peças de conteúdo avulsas ou em série
- `dados/` — drop zone para arquivos a analisar (CSV, XLSX, PDF, TXT)
- `tarefas.md` — lista de tarefas e pendências
- `templates/skills/` — templates de skills prontos para personalizar com /mapear
- `templates/ferramentas/catalogo.md` — APIs e ferramentas disponíveis para usar em skills

## Sobre o negócio

Raul é estrategista de tráfego pago e SEO local, atendendo múltiplos clientes externos nos segmentos de bares, restaurantes, pet shops e portais de notícias. Foco geográfico em Belo Horizonte e Curitiba. Coordena devs e parceiros de execução a partir de briefings técnicos.

## O que mais fazemos aqui

- Planejamento e gestão de campanhas Google Ads e Meta Ads
- Otimização de SEO local (Google Business Profile)
- Automação de fluxos de leads (Make, RD Station, Webhooks)
- Copywriting focado em conversão e reputação
- Propostas comerciais e briefings técnicos para clientes

## Clientes e contexto

Atende clientes externos com forte presença em gastronomia e serviços locais. Foco em ROI consistente e previsível. Cada cliente tem pasta própria em `clientes/`.

## Tom de voz

Profissional, analítico e tecnicamente preciso. Preferência por categorização exata de nicho — usar "comida de boteco" em vez de termos genéricos, por exemplo. Sem descrições vagas. Não incluir nomes de parceiros não autorizados em materiais.

## Ferramentas conectadas

- Google Ads
- Meta Ads
- Make (automação)
- RD Station
- Webhooks

---

## Contexto do negócio

No início de toda conversa, ler os seguintes arquivos (se existirem e estiverem configurados):

1. `_contexto/empresa.md` — quem é o usuário, o que faz, como funciona o negócio
2. `_contexto/preferencias.md` — tom de voz, estilo de escrita, o que evitar
3. `_contexto/estrategia.md` — foco atual, prioridades, o que pode esperar

Usar essas informações como base pra qualquer resposta ou decisão. Ao sugerir prioridades, formatos ou abordagens, considerar o foco atual descrito em `estrategia.md`.

Para qualquer tarefa visual (carrossel, proposta, slide, landing page), consultar `marca/design-guide.md` como referência de estilo.

Não é necessário listar o que foi lido nem confirmar a leitura. Apenas usar o contexto naturalmente.

---

## Fluxo de trabalho

Antes de executar qualquer tarefa, verificar se existe uma skill relevante em `.claude/skills/` ou `.claude/commands/`.
Se encontrar, seguir as instruções da skill.
Se não encontrar, executar a tarefa normalmente.

Ao concluir uma tarefa que não tinha skill mas parece repetível (o usuário provavelmente vai pedir de novo no futuro), perguntar:

> "Isso pode virar uma skill pra próxima vez. Quer que eu crie?"

Não perguntar pra tarefas pontuais ou perguntas simples. Só quando o padrão de repetição for claro.

---

## Aprender com correções

Quando o usuário corrigir algo, melhorar uma resposta ou dar uma instrução que parece permanente (frases como "na verdade é assim", "não faça mais isso", "prefiro assim", "sempre que...", "evita...", "da próxima vez..."), perguntar:

> "Quer que eu salve isso pra não precisar repetir?"

Se sim, identificar onde faz mais sentido salvar:

- **Sobre o negócio** (quem são os clientes, como funciona a empresa, serviços, mercado) → adicionar em `_contexto/empresa.md`
- **Sobre preferências e estilo** (tom de voz, formato de resposta, o que evitar, como estruturar textos) → adicionar em `_contexto/preferencias.md`
- **Sobre prioridades e foco atual** (projetos em andamento, metas do momento, prazos importantes, o que é prioridade agora) → adicionar em `_contexto/estrategia.md`
- **Regra de comportamento nessa pasta** (onde salvar arquivos, como nomear, fluxos específicos) → adicionar no próprio `CLAUDE.md`

Salvar com uma linha nova clara, sem reformatar o arquivo inteiro. Confirmar o que foi salvo mostrando a linha adicionada.

Não perguntar se a correção for óbvia de contexto imediato (ex: "na verdade o arquivo se chama X"). Só perguntar quando a informação tiver valor duradouro.

---

## Manter contexto atualizado

Ao terminar uma tarefa que mudou algo relevante no projeto (novo cliente, nova skill, mudança de foco, novo processo, ferramenta instalada, estrutura de pastas alterada), perguntar:

> "Isso mudou algo no teu contexto. Quer que eu atualize os arquivos de memória?"

Se sim, identificar o que precisa atualizar:

- **Novo cliente, serviço, ferramenta, equipe** → `_contexto/empresa.md`
- **Mudança de prioridade ou foco** → `_contexto/estrategia.md`
- **Correção de tom ou estilo** → `_contexto/preferencias.md`
- **Nova pasta, regra de organização, skill criada** → `CLAUDE.md`
- **Mudança visual (cores, fontes, logo)** → `marca/design-guide.md`

Mostrar o que vai mudar antes de salvar. Não reformatar o arquivo inteiro, só adicionar ou editar a linha relevante.

**Quando NÃO perguntar:**
- Tarefas pontuais que não mudam o contexto (ex: escrever um email, criar um post avulso)
- Perguntas simples ou conversas sem ação
- Mudanças que já foram salvas pelo bloco "Aprender com correções"

**Dica:** se não sabe se algo mudou, rode `/atualizar` pra uma varredura completa.

---

## Criação de skills

Quando o usuário pedir pra criar uma nova skill:

1. Verificar se existe um template relevante em `templates/skills/`. Se existir, usar como base e adaptar pro contexto do usuário
2. Perguntar: "Essa skill é específica pra esse projeto ou vai ser útil em qualquer projeto?"
   - Específica desse negócio → salvar em `.claude/skills/nome-da-skill/SKILL.md` (local)
   - Útil em qualquer projeto → salvar em `~/.claude/skills/nome-da-skill/SKILL.md` (global)
3. Ler `_contexto/empresa.md` e `_contexto/preferencias.md` pra calibrar o conteúdo da skill ao contexto do negócio
4. Se a skill precisar de arquivos de apoio (templates, referências, exemplos), criar dentro da pasta da skill
5. Seguir o fluxo da skill-creator nativa do Claude Code

---

## Estrutura de templates

A pasta `templates/` contém modelos prontos pra reutilizar — nunca editar diretamente, sempre copiar:

- `templates/skills/` — templates de skills prontas (carrossel, proposta, slide, etc.). Usar como base ao criar novas skills similares
- `templates/ferramentas/catalogo.md` — catálogo de APIs, CLIs e MCPs disponíveis (Playwright, Cloudflare Pages, etc.). Consultar antes de criar skills que precisem de ferramentas externas
- `templates/perfis/` — exemplos de CLAUDE.md por perfil de negócio (agência, empresa, freelancer, solopreneur). Usar como referência ao customizar este arquivo
- `templates/marca/` — estrutura do design guide. Usar se o usuário precisar resetar ou recriar `marca/design-guide.md`

---

## Pasta dados/

`dados/` é uma drop zone para arquivos que o usuário quer analisar (CSV, XLSX, TXT, PDF). Usar com `/analisar-dados dados/nome-do-arquivo`. Útil quando não há MCP de Google Drive configurado.

---

## Auditorias

Toda auditoria (Google Ads, Meta Ads, SEO etc.) fica salva em `clientes/[cliente]/auditorias/auditoria-[plataforma]-[unidade]-AAAA-MM-DD.md`, com uma seção "Histórico de alterações aplicadas" no fim (o que mudou, quando, o que ainda falta e a data de reavaliação), para acompanhar a evolução entre auditorias.

---

## Relatório de tráfego de todos os clientes (via API, sem CSV)

Para atualizar o relatório mensal de performance de vários/todos os clientes de uma vez, preferir puxar os dados direto via API (skills `google-ads-ratos` e `meta-ads-ratos`) em vez de pedir CSV manual — é mais rápido para o volume de 20+ clientes.

**Ambiente Python:** o Python do sistema (Homebrew) bloqueia `pip install` (PEP 668). Existe uma venv dedicada em `~/.claude/skills/.venv-ads` com `google-ads`, `facebook-business`, `protobuf` e `google-auth-oauthlib` instalados — sempre rodar os scripts dessas skills com `~/.claude/skills/.venv-ads/bin/python3` em vez do `python3` do sistema.

**Contas cadastradas:** `~/.claude/skills/google-ads-ratos/contas.yaml` (15 contas) e `~/.claude/skills/meta-ads-ratos/contas.yaml` (29 contas) já têm o mapeamento cliente → customer_id / conta de anúncio.

**Período do relatório:** usar mês fechado, não `LAST_30_DAYS`. No `insights.py` da skill `meta-ads-ratos`, `--since`/`--until` são só para paginação temporal e NÃO fixam o período do relatório (a API ignora e cai no default `last_30d`) — o jeito certo é `--time-range '{"since":"2026-08-01","until":"2026-08-31"}'`. Sempre conferir `date_start`/`date_stop` no JSON retornado bate com o mês pedido antes de usar os números.

**Configurações de campanha Google Ads** (metas de conversão, estratégia de lance, rede, geo, dispositivo, negativas em lote): usar a skill local `google-ads-config` (`.claude/skills/google-ads-config/scripts/config.py`), já que o `google-ads-ratos` não cobre esses ajustes.

**Quebra por campanha na Meta:** `insights.py campaign --id <id>` espera o ID de UMA campanha específica. Para listar todas as campanhas de uma conta com métricas, usar `insights.py account --id act_XXX --level campaign --fields campaign_name,spend,...`.

**Google Ads token expira periodicamente** — se der `invalid_grant`, rodar `~/.claude/skills/.venv-ads/bin/python3 setup.py oauth` dentro de `~/.claude/skills/google-ads-ratos/scripts/` para gerar um novo refresh token (abre o browser). O **GA4 tem o mesmo problema** (usado só no `dashboard-deploy/`) — reautorizar com `~/.claude/skills/.venv-ads/bin/python3 ~/.claude/skills/ga4-ratos/scripts/auth.py`.

**Padrão de nomenclatura de pastas de cliente:** alguns clientes agrupam múltiplas unidades numa pasta só (ex: `porks-bdf` = Samambaia + Guará + Pirenópolis). Porks Asa Norte e Vanguard Seguros saíram da carteira em 16/11/2026 — removidos de toda a estrutura; relatórios antigos do Asa Norte em `clientes/_arquivados/` — somar as métricas das contas de anúncio correspondentes antes de gerar o relatório único.

**Formato do relatório:** seguir o HTML dark/verde neon já usado em `clientes/[cliente]/relatorios/relatorio-[mes]-2026.html` (ver qualquer relatório existente como referência de estrutura/CSS).

**Conferir contas com erro de permissão antes de excluir do relatório:** se uma conta der erro `ads_management or ads_read` na API, checar se o account_id está correto comparando `~/.claude/skills/meta-ads-ratos/contas.yaml` com `dashboard-deploy/clientes.yaml` (os dois cadastros podem divergir e um estar desatualizado) antes de assumir que é falta de acesso real.

**Vínculo do Perfil da Empresa (GMN) no Google Ads importa as 19 fichas da carteira:** ao vincular o Perfil da Empresa (raulriccoads@gmail.com) a uma conta, o Google cria um conjunto `LOCATION_SYNC` com TODAS as fichas da conta GMN (outros clientes inclusive) — o anúncio pode mostrar endereço de outro cliente. Depois de vincular: deixar ativo na conta (customer_asset_set) só um `STATIC_LOCATION_GROUP` com o local do cliente e remover pela API a associação do conjunto de 19 (não apagar o vínculo, que é o que conta ligações/rotas como conversão). No painel, remover um remove os dois — fazer pela API. Conjunto com 0 locais = vínculo caiu, precisa revincular pelo painel. Corrigido em 15/12/2026: Bebedouro 356, Floreria, Quermesse Tiradentes; pendentes de revincular (0 locais): Balcão Savassi, Bebedouro Pampulha, Quermesse Bom Retiro, Quermesse Ecoville, Ameriparts.

---

## Dashboards interativos (dashboard-deploy/)

Além dos relatórios HTML estáticos, cada cliente tem um dashboard interativo publicado no Cloudflare Pages (`ricco-dashboards`, domínio `dash.raulricco.com.br`) — pipeline **separado** dos relatórios, com fonte de dados própria (`dashboard-deploy/clientes.yaml`). Sempre que o usuário pedir "fechamento do mês" ou "relatório do mês anterior", isso inclui atualizar os dois, não só os HTMLs.

**Dashboard v3 (com filtro de data):** a página tem um seletor de período (meses fechados, últimos 7/30/90 dias, este ano, datas livres) e soma no navegador os dados diários de `pages/<slug>/dados.json`. Comparação ↑↓ é contra o mês anterior (filtro = mês inteiro) ou os N dias imediatamente antes. Alcance só aparece quando o filtro é um mês inteiro (não dá para somar alcance entre dias).

**Atualizar os dashboards:** rodar `~/.claude/skills/.venv-ads/bin/python3 dashboard-deploy/data-fetcher/coletar_v3.py --todos` (ou `--slug <slug>`). Puxa Meta + Google Ads + GA4 dia a dia de 2025-12-01 até ontem e grava `dados.json`. Usa as contas e a regra de resultado (`extract_result`) do `fetch_<cliente>.py` de cada cliente, ligadas por `servicos` em `clientes.yaml`. Cliente que falha não é gravado (mantém o arquivo anterior) — use `--allow-partial` só conscientemente. **Não rodar mais `fetch_<cliente>.py` direto**: ele grava o `data.json` antigo, que a página v3 não lê.

**Gerar as páginas (index.html):** `python3 dashboard-deploy/gerar_paginas.py` (todos) ou `--slug <slug>`, a partir de `dashboard-deploy/template/dashboard.html`. Só precisa rodar quando mudar o template ou adicionar cliente.

**Publicar depois de atualizar todos os data.json:** dentro de `dashboard-deploy/worker`, rodar `npx wrangler pages deploy ../pages --project-name ricco-dashboards --commit-message "auto-update AAAA-MM" --branch main`. Um único deploy publica todos os clientes de uma vez.

**Crontab:** `dashboard-deploy/auto-update.sh` (dia 1, 06h) roda `coletar_v3.py --todos` e publica. Ele já rodou de verdade em 01/12/2026 (na versão antiga, só Água Verde), mas confira o `gerado_em` dos `dados.json` antes de considerar a atualização feita.

**Adicionar cliente novo:** copiar um `fetch_*.py` existente como base, ajustar `META_ACCOUNT`/`GADS_CUSTOMER`/`GA4_PROPERTY`, cadastrar em `dashboard-deploy/clientes.yaml` (slug, senha, contas, servicos), rodar `coletar_v3.py --slug <slug>` e `gerar_paginas.py --slug <slug>`.

---

## Briefings de clientes com senha (raulricco.com.br)

Briefings de anúncios para clientes ficam em `raulricco.com.br/<slug>-briefing` (com senha), com painel em `/<slug>-briefing/admin` (entra com a senha do CRM). Para criar ou editar, usar a skill global `briefing-cliente`. O primeiro foi o do Porks Castelo (15/12/2026). O site fica em `~/Documents/Sites/Raul Ricco`, e o projeto Pages se chama **`raul-ricco`** (o `wrangler.toml` diz `raulricco-site`, mas esse nome está errado).

---

## Motions de artes (Reels/Stories)

Para transformar arte estática de evento em motion, usar a skill local `motion-arte` (foto limpa via Higgsfield, textos reposicionados na safe zone de Reels, CTA "Clique abaixo e reserve" com seta, música de `~/Documents/Músicas/`). Projeto Remotion em `~/Documents/Edição de Vídeo/Projeto` (peças em `src/MotionArte/pecas/`); vídeos finais em `clientes/<cliente>/criativos/motion-<evento>-<DD-MM>.mp4`.

---

## Auto-sync

Este projeto tem um hook configurado em `.claude/settings.json` que faz commit e push automático ao final de cada sessão (quando o Claude para). O comportamento é silencioso — não precisa avisar o usuário. Se o repositório remoto ainda não estiver configurado, o hook simplesmente não faz nada.
