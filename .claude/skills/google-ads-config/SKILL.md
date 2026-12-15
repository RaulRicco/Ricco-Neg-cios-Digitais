---
name: google-ads-config
description: Ajusta configurações de campanha Google Ads que o google-ads-ratos não cobre — metas de conversão (qual ação conta como conversão / "contar só reservas"), estratégia de lance (maximizar cliques com teto de CPC, maximizar conversões, CPA desejado, valor), Rede de Display e parceiros de pesquisa, segmentação por presença, ajuste por dispositivo e negativas em lote em várias campanhas. Use quando o usuário disser "conta só reservas", "tira rotas da conversão", "muda o lance pra maximizar conversões", "coloca teto de CPC", "desliga display", "segmentação por presença", "reduz lance no computador", "aplica negativas nas campanhas", ou ao executar planos de ação de auditoria do Google Ads.
---

# Google Ads Config

Complemento local do `google-ads-ratos` para configurações de campanha. Usa o mesmo login (`~/.claude/skills/google-ads-ratos/.env`) e o mesmo Python:

```bash
PY=~/.claude/skills/.venv-ads/bin/python3
CFG=.claude/skills/google-ads-config/scripts/config.py
```

Customer IDs: `~/.claude/skills/google-ads-ratos/contas.yaml`. IDs de campanha: `read.py campaigns` do google-ads-ratos.

**Por que separado:** o `google-ads-ratos` é clone de um repositório externo. Se eu mexer nele, o próximo `git pull` apaga.

## Comandos

Todo comando que escreve aceita `--validate`, que simula na API sem aplicar.

| Comando | O que faz | Exemplo |
|---|---|---|
| `goals` | Lista metas da conta e das campanhas ativas, se cada uma é de lance, e quais ações caem em cada meta | `$PY $CFG goals --customer-id 123` |
| `only-goal` | Deixa **só** as metas informadas como de lance e desliga as demais (`--campaign-id` ou `--account`) | `$PY $CFG only-goal --customer-id 123 --campaign-id 456 --meta SUBMIT_LEAD_FORM~WEBSITE` |
| `goal` | Liga ou desliga uma meta específica | `$PY $CFG goal --customer-id 123 --campaign-id 456 --meta GET_DIRECTIONS~GOOGLE_HOSTED --biddable off` |
| `bidding` | Troca a estratégia: `MAXIMIZE_CLICKS` (`--cpc-ceiling` em R$), `MAXIMIZE_CONVERSIONS`, `TARGET_CPA` (`--target-cpa` em R$) ou `MAXIMIZE_CONVERSION_VALUE` (`--target-roas`) | `$PY $CFG bidding --customer-id 123 --campaign-id 456 --strategy MAXIMIZE_CLICKS --cpc-ceiling 1.20` |
| `network` | Liga ou desliga a Rede de Display e os parceiros de pesquisa | `$PY $CFG network --customer-id 123 --campaign-id 456 --display off --partners off` |
| `geo-type` | `PRESENCE` ou `PRESENCE_OR_INTEREST` | `$PY $CFG geo-type --customer-id 123 --campaign-id 456 --type PRESENCE` |
| `device` | Ajuste de lance por dispositivo, em % | `$PY $CFG device --customer-id 123 --campaign-id 456 --device DESKTOP --percent -30` |
| `negatives` | Negativas em lote. `--campaign-id` pode ser repetido. Pula as que já existem | `$PY $CFG negatives --customer-id 123 --campaign-id 456 --campaign-id 789 --terms "vagas,emprego,ifood"` |

## Como as metas de conversão funcionam (importante)

- A coluna "Conversões" e o lance usam **metas** (`CATEGORIA~ORIGEM`), não ações individuais. Exemplos: `SUBMIT_LEAD_FORM~WEBSITE` (reserva do site via GA4), `GET_DIRECTIONS~GOOGLE_HOSTED` (pedidos de rota), `STORE_VISIT~STORE`, `ENGAGEMENT~YOUTUBE_HOSTED`.
- Campanhas com `goal_config_level = CAMPAIGN` têm metas próprias e **ignoram** as metas da conta. Por isso, em "contar só reservas", rodar `only-goal` em **cada campanha ativa** e também com `--account`, para valer nas campanhas futuras.
- Desligar uma meta não apaga dados: a ação continua em "todas as conversões". Só sai da coluna "Conversões" e do lance.
- Depois de mudar a meta, **avisar o usuário** que a coluna "Conversões" vai cair nos relatórios por mudança de critério, não por piora. Registrar a nova base de comparação.

## Fluxo "contar só reservas"

1. `goals --customer-id X`: ver as metas e qual ação é a reserva (normalmente `SUBMIT_LEAD_FORM~WEBSITE`).
2. Para cada campanha ativa: `only-goal --campaign-id C --meta SUBMIT_LEAD_FORM~WEBSITE`.
3. `only-goal --account --meta SUBMIT_LEAD_FORM~WEBSITE`.
4. Se alguma campanha estiver em `MAXIMIZE_CONVERSION_VALUE` sem valor nas conversões, trocar para `MAXIMIZE_CONVERSIONS`. Senão ela trava e para de gastar (aconteceu na Floreria: R$0,47/dia com orçamento de R$10).
5. `goals` de novo para conferir.

## Falso positivo de política em palavra-chave

Se `create.py keyword` der `POLICY_ERROR`, ver o motivo com `policy_violation_details`. Se for `is_exemptible: True` e o negócio for legítimo, recriar a palavra-chave com `exempt_policy_violation_keys` (policy_name + violating_text). Ela vai para revisão manual do Google.

Caso real: "bar bom retiro" e "boteco bom retiro" foram barradas como RECREATIONAL_DRUGS, porque o Google associa "retiro" com retiro de ayahuasca. Registrar no histórico da auditoria e conferir a aprovação depois.

## Regras

1. **Confirmar com o usuário antes de aplicar.** Na dúvida, rodar primeiro com `--validate`.
2. Estratégia de lance segue os Quality Gates do `ads-ratos`: menos de 30 conversões/mês → Maximizar cliques com teto; 30 a 50 → Maximizar conversões; mais de 50 → CPA desejado.
3. Depois de aplicar, registrar no **Histórico de alterações aplicadas** da auditoria do cliente (`clientes/[cliente]/auditorias/`), com data, o que mudou e quando reavaliar.
4. Nunca usar MCPs para isso, só este script.
