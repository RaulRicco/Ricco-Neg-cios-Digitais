#!/usr/bin/env python3
"""
Google Ads Config — ajustes de configuração que o google-ads-ratos não cobre.

Subcomandos:
  goals       Lista metas de conversão (conta e campanhas) e se são de lance
  goal        Liga/desliga uma meta (categoria~origem) numa campanha ou na conta
  only-goal   Deixa SÓ uma meta como de lance (desliga as demais) — campanha ou conta
  bidding     Troca estratégia de lance (MAXIMIZE_CLICKS, MAXIMIZE_CONVERSIONS,
              TARGET_CPA, MAXIMIZE_CONVERSION_VALUE) e teto de CPC
  network     Liga/desliga Rede de Display e parceiros de pesquisa
  geo-type    Segmentação geográfica: PRESENCE ou PRESENCE_OR_INTEREST
  device      Ajuste de lance por dispositivo (ex: -30 = -30%)
  negatives   Negativas em lote em uma ou mais campanhas

Todas as escritas aceitam --validate (simula na API sem aplicar).
Usa o login do google-ads-ratos (~/.claude/skills/google-ads-ratos/.env).
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.expanduser("~/.claude/skills/google-ads-ratos/scripts"))
from lib import init_client, run_query  # noqa: E402

DEVICE_IDS = {"DESKTOP": 30000, "MOBILE": 30001, "TABLET": 30002}


def out(obj):
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def err(e):
    failure = getattr(e, "failure", None)
    msgs = [x.message for x in failure.errors] if failure else [str(e)]
    out({"status": "erro", "mensagens": msgs})
    sys.exit(1)


def mutate(client, service_name, method, customer_id, ops, validate):
    svc = client.get_service(service_name)
    try:
        resp = getattr(svc, method)(
            request={"customer_id": customer_id, "operations": ops, "validate_only": validate}
        )
    except Exception as e:  # GoogleAdsException
        err(e)
    if validate:
        return ["(validado, nada aplicado)"]
    return [r.resource_name for r in resp.results]


def bool_arg(v):
    v = str(v).lower()
    if v in ("true", "on", "sim", "1", "yes"):
        return True
    if v in ("false", "off", "nao", "não", "0", "no"):
        return False
    raise argparse.ArgumentTypeError("use on/off ou true/false")


# --------------------------------------------------------------------------- goals
def cmd_goals(a):
    rows = run_query(a.customer_id, "SELECT customer_conversion_goal.category, customer_conversion_goal.origin, customer_conversion_goal.biddable FROM customer_conversion_goal")
    conta = [{"meta": f"{r['customer_conversion_goal']['category']}~{r['customer_conversion_goal']['origin']}",
              "lance": r["customer_conversion_goal"].get("biddable", False)} for r in rows]
    where = f"campaign.id = {a.campaign_id}" if a.campaign_id else "campaign.status = 'ENABLED'"
    rows = run_query(a.customer_id, f"SELECT campaign.id, campaign.name, campaign_conversion_goal.category, campaign_conversion_goal.origin, campaign_conversion_goal.biddable FROM campaign_conversion_goal WHERE {where}")
    camps = {}
    for r in rows:
        c = r["campaign"]; g = r["campaign_conversion_goal"]
        camps.setdefault(f"{c['name']} ({c['id']})", []).append(
            {"meta": f"{g['category']}~{g['origin']}", "lance": g.get("biddable", False)})
    acoes = run_query(a.customer_id, "SELECT conversion_action.name, conversion_action.category, conversion_action.origin, conversion_action.counting_type FROM conversion_action WHERE conversion_action.status = 'ENABLED'")
    out({"conta": conta, "campanhas": camps,
         "acoes_por_meta": [{"acao": r["conversion_action"]["name"],
                             "meta": f"{r['conversion_action']['category']}~{r['conversion_action'].get('origin')}",
                             "contagem": r["conversion_action"]["counting_type"]} for r in acoes]})


def _goal_ops(client, a, targets):
    """targets: list of (category~origin, biddable)."""
    ops = []
    if a.account:
        for meta, bid in targets:
            op = client.get_type("CustomerConversionGoalOperation")
            op.update.resource_name = f"customers/{a.customer_id}/customerConversionGoals/{meta}"
            op.update.biddable = bid
            op.update_mask.paths.append("biddable")
            ops.append(op)
        return "CustomerConversionGoalService", "mutate_customer_conversion_goals", ops
    for meta, bid in targets:
        op = client.get_type("CampaignConversionGoalOperation")
        op.update.resource_name = f"customers/{a.customer_id}/campaignConversionGoals/{a.campaign_id}~{meta}"
        op.update.biddable = bid
        op.update_mask.paths.append("biddable")
        ops.append(op)
    return "CampaignConversionGoalService", "mutate_campaign_conversion_goals", ops


def _check_scope(a):
    if bool(a.account) == bool(a.campaign_id):
        out({"status": "erro", "mensagens": ["use --campaign-id OU --account"]}); sys.exit(1)


def cmd_goal(a):
    _check_scope(a)
    client = init_client()
    svc, method, ops = _goal_ops(client, a, [(a.meta.upper(), a.biddable)])
    out({"status": "ok", "validate": a.validate, "alterado": mutate(client, svc, method, a.customer_id, ops, a.validate)})


def cmd_only_goal(a):
    _check_scope(a)
    keep = {m.upper() for m in a.meta}
    if a.account:
        rows = run_query(a.customer_id, "SELECT customer_conversion_goal.category, customer_conversion_goal.origin, customer_conversion_goal.biddable FROM customer_conversion_goal")
        cur = {f"{r['customer_conversion_goal']['category']}~{r['customer_conversion_goal']['origin']}": r["customer_conversion_goal"].get("biddable", False) for r in rows}
    else:
        rows = run_query(a.customer_id, f"SELECT campaign_conversion_goal.category, campaign_conversion_goal.origin, campaign_conversion_goal.biddable FROM campaign_conversion_goal WHERE campaign.id = {a.campaign_id}")
        cur = {f"{r['campaign_conversion_goal']['category']}~{r['campaign_conversion_goal']['origin']}": r["campaign_conversion_goal"].get("biddable", False) for r in rows}
    missing = keep - set(cur)
    if missing:
        out({"status": "erro", "mensagens": [f"meta inexistente: {m}" for m in missing], "metas_disponiveis": sorted(cur)}); sys.exit(1)
    targets = [(m, m in keep) for m, bid in cur.items() if bid != (m in keep)]
    if not targets:
        out({"status": "ok", "mensagem": "nada a mudar", "lance": sorted(keep)}); return
    client = init_client()
    svc, method, ops = _goal_ops(client, a, targets)
    res = mutate(client, svc, method, a.customer_id, ops, a.validate)
    out({"status": "ok", "validate": a.validate,
         "ligadas": [m for m, b in targets if b], "desligadas": [m for m, b in targets if not b], "alterado": res})


# --------------------------------------------------------------------------- campaign settings
def _campaign_op(client, a):
    op = client.get_type("CampaignOperation")
    op.update.resource_name = f"customers/{a.customer_id}/campaigns/{a.campaign_id}"
    return op


def cmd_bidding(a):
    client = init_client()
    op = _campaign_op(client, a)
    c = op.update
    s = a.strategy.upper()
    micros = lambda v: int(round(float(v) * 1_000_000))
    if s == "MAXIMIZE_CLICKS":
        c.target_spend.cpc_bid_ceiling_micros = micros(a.cpc_ceiling) if a.cpc_ceiling else 0
        op.update_mask.paths.append("target_spend.cpc_bid_ceiling_micros")
    elif s == "MAXIMIZE_CONVERSIONS":
        c.maximize_conversions.target_cpa_micros = 0
        op.update_mask.paths.append("maximize_conversions.target_cpa_micros")
    elif s == "TARGET_CPA":
        if not a.target_cpa:
            out({"status": "erro", "mensagens": ["TARGET_CPA exige --target-cpa (em reais)"]}); sys.exit(1)
        c.maximize_conversions.target_cpa_micros = micros(a.target_cpa)
        op.update_mask.paths.append("maximize_conversions.target_cpa_micros")
    elif s == "MAXIMIZE_CONVERSION_VALUE":
        c.maximize_conversion_value.target_roas = float(a.target_roas) if a.target_roas else 0.0
        op.update_mask.paths.append("maximize_conversion_value.target_roas")
    else:
        out({"status": "erro", "mensagens": [f"estratégia não suportada: {s}"]}); sys.exit(1)
    res = mutate(client, "CampaignService", "mutate_campaigns", a.customer_id, [op], a.validate)
    out({"status": "ok", "validate": a.validate, "estrategia": s, "alterado": res})


def cmd_network(a):
    if a.display is None and a.partners is None:
        out({"status": "erro", "mensagens": ["informe --display e/ou --partners"]}); sys.exit(1)
    client = init_client()
    op = _campaign_op(client, a)
    if a.display is not None:
        op.update.network_settings.target_content_network = a.display
        op.update_mask.paths.append("network_settings.target_content_network")
    if a.partners is not None:
        op.update.network_settings.target_partner_search_network = a.partners
        op.update_mask.paths.append("network_settings.target_partner_search_network")
    res = mutate(client, "CampaignService", "mutate_campaigns", a.customer_id, [op], a.validate)
    out({"status": "ok", "validate": a.validate, "alterado": res})


def cmd_geo_type(a):
    client = init_client()
    op = _campaign_op(client, a)
    op.update.geo_target_type_setting.positive_geo_target_type = getattr(
        client.enums.PositiveGeoTargetTypeEnum, a.type.upper())
    op.update_mask.paths.append("geo_target_type_setting.positive_geo_target_type")
    res = mutate(client, "CampaignService", "mutate_campaigns", a.customer_id, [op], a.validate)
    out({"status": "ok", "validate": a.validate, "alterado": res})


def cmd_device(a):
    client = init_client()
    op = client.get_type("CampaignCriterionOperation")
    op.update.resource_name = f"customers/{a.customer_id}/campaignCriteria/{a.campaign_id}~{DEVICE_IDS[a.device.upper()]}"
    op.update.bid_modifier = 1 + float(a.percent) / 100
    op.update_mask.paths.append("bid_modifier")
    res = mutate(client, "CampaignCriterionService", "mutate_campaign_criteria", a.customer_id, [op], a.validate)
    out({"status": "ok", "validate": a.validate, "dispositivo": a.device.upper(), "ajuste": f"{float(a.percent):+.0f}%", "alterado": res})


def cmd_negatives(a):
    client = init_client()
    terms = [t.strip() for t in a.terms.split(",") if t.strip()]
    mt = getattr(client.enums.KeywordMatchTypeEnum, a.match_type.upper())
    result = {}
    for camp in a.campaign_id:
        existing = {r["campaign_criterion"]["keyword"]["text"].lower() for r in run_query(
            a.customer_id,
            f"SELECT campaign_criterion.keyword.text FROM campaign_criterion WHERE campaign.id = {camp} "
            "AND campaign_criterion.negative = TRUE AND campaign_criterion.type = 'KEYWORD'")}
        ops = []
        for t in terms:
            if t.lower() in existing:
                continue
            op = client.get_type("CampaignCriterionOperation")
            op.create.campaign = f"customers/{a.customer_id}/campaigns/{camp}"
            op.create.negative = True
            op.create.keyword.text = t
            op.create.keyword.match_type = mt
            ops.append(op)
        skipped = [t for t in terms if t.lower() in existing]
        created = mutate(client, "CampaignCriterionService", "mutate_campaign_criteria", a.customer_id, ops, a.validate) if ops else []
        result[camp] = {"criadas": len(ops), "ja_existiam": skipped, "detalhe": created}
    out({"status": "ok", "validate": a.validate, "match_type": a.match_type.upper(), "campanhas": result})


# --------------------------------------------------------------------------- parser
def main():
    p = argparse.ArgumentParser(description="Google Ads Config")
    sub = p.add_subparsers(dest="cmd", required=True)

    def base(name, help_, campaign=True, multi=False):
        s = sub.add_parser(name, help=help_)
        s.add_argument("--customer-id", required=True)
        if campaign:
            if multi:
                s.add_argument("--campaign-id", required=True, action="append", help="repetível")
            else:
                s.add_argument("--campaign-id", required=True)
        s.add_argument("--validate", action="store_true", help="só valida na API, não aplica")
        return s

    s = sub.add_parser("goals", help="lista metas"); s.add_argument("--customer-id", required=True); s.add_argument("--campaign-id"); s.set_defaults(f=cmd_goals)

    for name, fn in (("goal", cmd_goal), ("only-goal", cmd_only_goal)):
        s = base(name, "metas de conversão", campaign=False)
        s.add_argument("--campaign-id"); s.add_argument("--account", action="store_true")
        if name == "goal":
            s.add_argument("--meta", required=True, help="CATEGORIA~ORIGEM, ex: GET_DIRECTIONS~GOOGLE_HOSTED")
            s.add_argument("--biddable", required=True, type=bool_arg)
        else:
            s.add_argument("--meta", required=True, action="append", help="meta(s) que ficam de lance; repetível")
        s.set_defaults(f=fn)

    s = base("bidding", "estratégia de lance")
    s.add_argument("--strategy", required=True)
    s.add_argument("--cpc-ceiling", help="teto de CPC em reais (MAXIMIZE_CLICKS)")
    s.add_argument("--target-cpa", help="CPA desejado em reais (TARGET_CPA)")
    s.add_argument("--target-roas", help="ROAS desejado, ex 4.0 (MAXIMIZE_CONVERSION_VALUE)")
    s.set_defaults(f=cmd_bidding)

    s = base("network", "redes"); s.add_argument("--display", type=bool_arg); s.add_argument("--partners", type=bool_arg); s.set_defaults(f=cmd_network)
    s = base("geo-type", "tipo de geo"); s.add_argument("--type", required=True, choices=["PRESENCE", "PRESENCE_OR_INTEREST"]); s.set_defaults(f=cmd_geo_type)
    s = base("device", "ajuste por dispositivo"); s.add_argument("--device", required=True, choices=list(DEVICE_IDS)); s.add_argument("--percent", required=True, help="ex -30 ou 20"); s.set_defaults(f=cmd_device)
    s = base("negatives", "negativas em lote", multi=True)
    s.add_argument("--terms", required=True, help="separadas por vírgula")
    s.add_argument("--match-type", default="PHRASE", choices=["EXACT", "PHRASE", "BROAD"])
    s.set_defaults(f=cmd_negatives)

    a = p.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
