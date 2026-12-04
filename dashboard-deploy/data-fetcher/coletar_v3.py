#!/usr/bin/env python3
"""
Coletor do dashboard v3 (com filtro de data) — gera pages/<slug>/dados.json com dados DIÁRIOS
de um período longo (padrão: desde 2025-12-01 até ontem). A página soma no navegador
qualquer período que o cliente escolher no filtro.

Conteúdo do dados.json (linhas compactas, datas como índice de dia a partir de cobertura.start):
  meta    — campanha×dia e anúncio×dia (investimento, impressões, cliques, resultado)
            + alcance da conta por mês fechado (alcance não pode ser somado entre dias)
  google  — campanha×dia, palavra-chave×dia, termo de busca×dia
  ga4     — sessões por origem/mídia×dia, eventos×dia

O resultado da Meta usa o extract_result() do fetch_<slug>.py de cada cliente
(mesma regra dos relatórios e do dashboard v2). As contas vêm do fetch_<slug>.py,
ligadas/desligadas por `servicos` em clientes.yaml (igual ao coletar_v2).

Uso:
  python3 coletar_v3.py --todos
  python3 coletar_v3.py --slug boi-dourado --slug floreria
  python3 coletar_v3.py --todos --inicio 2026-01-01 --fim 2026-11-30
  --allow-partial  grava mesmo se alguma fonte falhar (padrão: não grava e mantém o arquivo antigo)

Rodar com ~/.claude/skills/.venv-ads/bin/python3
"""
import argparse, importlib.util, json, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
FETCH_DIR = ROOT / "data-fetcher"
PAGES = ROOT / "pages"
CFG_DIR = ROOT / "config"
SK = Path.home() / ".claude/skills"
PY = sys.executable
ESPECIAIS = {"acougueiro-agua-verde": "fetch_acougueiro.py"}
INICIO_PADRAO = "2025-12-01"
SKIP_EVENTS = {
    "gtm.js", "gtm.dom", "gtm.load", "gtm.click", "gtm.linkClick", "gtm.historyChange",
    "gtm.scrollDepth", "gtm.timer", "optimize.activate", "_session_start", "_first_visit",
    "page_view", "PageView", "session_start", "first_visit", "user_engagement", "scroll",
}


class Falha(Exception):
    pass


TEMPORARIOS = ("temporarily unavailable", "unknown error", "please retry", "rate limit", "too many calls",
               "reduce the amount of data", "deadline", "unavailable", "timed out")


def run_json(args, label, timeout=600, tentativas=4, env=None):
    """Roda o script e devolve o JSON; repete com espera em erros temporários da API."""
    import time
    for n in range(tentativas):
        try:
            return _run_json(args, label, timeout, env)
        except (Falha, subprocess.TimeoutExpired) as ex:
            if n == tentativas - 1 or not any(t in str(ex).lower() for t in TEMPORARIOS + ("timeout",)):
                raise
            time.sleep(15 * (n + 1))


def _run_json(args, label, timeout, env=None):
    r = subprocess.run([PY] + [str(a) for a in args], capture_output=True, text=True, timeout=timeout, env=env)
    out = r.stdout
    idx = [p for p in (out.find("["), out.find("{")) if p >= 0]
    if r.returncode != 0 or not idx:
        # Os scripts das skills imprimem o erro da API como JSON ("message") — mostra isso, não o log do token
        import re
        msg = re.search(r'"(?:message|error_user_msg|hint)"\s*:\s*"([^"]+)"', out + (r.stderr or ""))
        raise Falha(f"{label}: {msg.group(1) if msg else (r.stderr or out).strip()[-200:]}")
    try:
        data = json.loads(out[min(idx):])
    except Exception as ex:
        raise Falha(f"{label}: JSON inválido ({ex})")
    if isinstance(data, dict) and data.get("error"):
        raise Falha(f"{label}: {str(data.get('error'))[:200]}")
    return data


def _carregar(path, nome):
    spec = importlib.util.spec_from_file_location(nome, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def carregar_fetch(slug):
    mod = _carregar(FETCH_DIR / ESPECIAIS.get(slug, f"fetch_{slug.replace('-', '_')}.py"), f"f3_{slug.replace('-', '_')}")
    if not hasattr(mod, "extract_result"):
        # fetch_acougueiro.py define a regra dentro de fetch_meta(); o texto é idêntico ao padrão
        # usado por 20 clientes (fetch_boi_dourado.py), então reaproveitamos esse.
        mod.extract_result = _carregar(FETCH_DIR / "fetch_boi_dourado.py", "f3__padrao").extract_result
    return mod


def meses(s, e):
    """Fatias mensais [ini, fim] cobrindo s..e (datas ISO)."""
    a, b = date.fromisoformat(s), date.fromisoformat(e)
    cur = a
    while cur <= b:
        prox = (cur.replace(day=28) + timedelta(days=4)).replace(day=1)
        yield cur.isoformat(), min(prox - timedelta(days=1), b).isoformat()
        cur = prox


class Indice:
    """Lista de valores únicos → índice (para não repetir nomes em cada linha)."""
    def __init__(self):
        self.lista, self.pos = [], {}

    def __call__(self, chave, valor=None):
        if chave not in self.pos:
            self.pos[chave] = len(self.lista)
            self.lista.append(valor if valor is not None else chave)
        return self.pos[chave]


def r2(v):
    return round(float(v or 0), 2)


def coletar_meta(mod, s, e, dia, labels):
    ins = SK / "meta-ads-ratos/scripts/insights.py"
    conta = mod.META_ACCOUNT
    camps, ads = Indice(), Indice()
    cd, ad = [], []

    def puxar(level, fields, a, b):
        return run_json([ins, "account", "--account", conta, "--level", level, "--fields", fields,
                         "--time-increment", "1", "--time-range", json.dumps({"since": a, "until": b}),
                         "--limit", "5000"], f"Meta {level} {a[:7]}")

    fatias = list(meses(s, e))
    with ThreadPoolExecutor(max_workers=3) as ex:
        res_c = list(ex.map(lambda f: puxar("campaign", "campaign_id,campaign_name,spend,impressions,clicks,actions,objective,optimization_goal", *f), fatias))
        res_a = list(ex.map(lambda f: puxar("ad", "ad_id,ad_name,campaign_id,spend,impressions,clicks,actions,objective,optimization_goal", *f), fatias))

    for rows in res_c:
        for r in rows:
            imp = int(float(r.get("impressions", 0) or 0))
            spend = r2(r.get("spend"))
            if not imp and not spend:
                continue
            label, qty, _ = mod.extract_result(r.get("objective", ""), r.get("optimization_goal", ""), r.get("actions", []), spend)
            ci = camps(r.get("campaign_id") or r.get("campaign_name"), r.get("campaign_name", "—"))
            cd.append([dia(r["date_start"]), ci, spend, imp, int(float(r.get("clicks", 0) or 0)), labels(label), qty])
    for rows in res_a:
        for r in rows:
            imp = int(float(r.get("impressions", 0) or 0))
            spend = r2(r.get("spend"))
            if not imp and not spend:
                continue
            label, qty, _ = mod.extract_result(r.get("objective", ""), r.get("optimization_goal", ""), r.get("actions", []), spend)
            ci = camps.pos.get(r.get("campaign_id"), -1)
            ai = ads(r.get("ad_id") or r.get("ad_name"), [r.get("ad_name", "—"), ci])
            ad.append([dia(r["date_start"]), ai, spend, imp, int(float(r.get("clicks", 0) or 0)), labels(label), qty])

    # Alcance da conta por mês (só faz sentido para o mês inteiro; não dá para somar dias)
    alc = run_json([ins, "account", "--account", conta, "--fields", "reach", "--time-increment", "monthly",
                    "--time-range", json.dumps({"since": s, "until": e}), "--limit", "500"], "Meta alcance mensal")
    alcance = {r["date_start"][:7]: int(float(r.get("reach", 0) or 0)) for r in alc
               if r.get("date_start", "")[8:10] == "01"}
    return {"camps": camps.lista, "ads": ads.lista, "cd": cd, "ad": ad, "alcance_mes": alcance}


def coletar_google(mod, s, e, dia):
    cid = mod.GADS_CUSTOMER.replace("-", "")
    gq = FETCH_DIR / "gaql.py"
    # Conta fora da MCC padrão (acesso direto): o fetch_<cliente>.py define GADS_LOGIN_CUSTOMER
    import os
    login = getattr(mod, "GADS_LOGIN_CUSTOMER", "").replace("-", "")
    genv = {**os.environ, "GOOGLE_ADS_LOGIN_CUSTOMER_ID": login} if login else None
    entre = f"segments.date BETWEEN '{s}' AND '{e}'"
    q_c = f"""SELECT segments.date, campaign.id, campaign.name, campaign.advertising_channel_type,
              metrics.cost_micros, metrics.impressions, metrics.clicks, metrics.conversions
              FROM campaign WHERE {entre} AND metrics.impressions > 0"""
    q_k = f"""SELECT segments.date, ad_group_criterion.criterion_id, ad_group.id,
              ad_group_criterion.keyword.text, ad_group_criterion.keyword.match_type,
              metrics.impressions, metrics.clicks, metrics.cost_micros, metrics.conversions
              FROM keyword_view WHERE {entre} AND metrics.impressions > 0"""
    q_s = f"""SELECT segments.date, search_term_view.search_term, metrics.impressions, metrics.clicks,
              metrics.cost_micros FROM search_term_view WHERE {entre} AND metrics.clicks > 0"""
    with ThreadPoolExecutor(max_workers=3) as ex:
        fc, fk, fs = (ex.submit(run_json, [gq, cid, q], lbl, env=genv) for q, lbl in
                      ((q_c, "Google campanhas"), (q_k, "Google palavras-chave"), (q_s, "Google termos")))
        rc, rk, rs = fc.result(), fk.result(), fs.result()

    camps, kws, sts = Indice(), Indice(), Indice()
    cd, kd, sd = [], [], []
    for r in rc:
        c, m = r.get("campaign", {}), r.get("metrics", {})
        tipo = str(c.get("advertising_channel_type", "")).title()
        ci = camps(c.get("id") or c.get("name"), [c.get("name", "—"), tipo])
        cd.append([dia(r["segments"]["date"]), ci, r2(m.get("cost")), int(m.get("impressions", 0) or 0),
                   int(m.get("clicks", 0) or 0), r2(m.get("conversions"))])
    for r in rk:
        k, m = r.get("ad_group_criterion", {}), r.get("metrics", {})
        kw = k.get("keyword", {})
        ki = kws((kw.get("text"), kw.get("match_type")), [kw.get("text", "—"), str(kw.get("match_type", "—")).title()])
        kd.append([dia(r["segments"]["date"]), ki, int(m.get("impressions", 0) or 0), int(m.get("clicks", 0) or 0),
                   r2(m.get("cost")), r2(m.get("conversions"))])
    for r in rs:
        m = r.get("metrics", {})
        si = sts(r.get("search_term_view", {}).get("search_term", "—"))
        sd.append([dia(r["segments"]["date"]), si, int(m.get("impressions", 0) or 0), int(m.get("clicks", 0) or 0),
                   r2(m.get("cost"))])
    return {"camps": camps.lista, "cd": cd, "kws": kws.lista, "kd": kd, "termos": sts.lista, "td": sd}


def coletar_ga4(mod, s, e, dia):
    rep = SK / "ga4-ratos/scripts/reports.py"
    base = [rep, "custom", "--property", mod.GA4_PROPERTY, "--start-date", s, "--end-date", e, "--limit", "250000"]
    with ThreadPoolExecutor(max_workers=2) as ex:
        f1 = ex.submit(run_json, base + ["--dimensions", "date,sessionSource,sessionMedium", "--metrics", "sessions"], "GA4 origens")
        f2 = ex.submit(run_json, base + ["--dimensions", "date,eventName", "--metrics", "eventCount"], "GA4 eventos")
        ro, re_ = f1.result(), f2.result()
    iso = lambda d: f"{d[:4]}-{d[4:6]}-{d[6:]}"
    srcs, evs = Indice(), Indice()
    od, ed = [], []
    for r in ro.get("rows", []):
        n = int(r.get("sessions", 0) or 0)
        if n:
            od.append([dia(iso(r["date"])), srcs((r.get("sessionSource"), r.get("sessionMedium")),
                                                 [r.get("sessionSource", ""), r.get("sessionMedium", "")]), n])
    for r in re_.get("rows", []):
        n, nome = int(r.get("eventCount", 0) or 0), r.get("eventName", "")
        if n and nome and nome not in SKIP_EVENTS:
            ed.append([dia(iso(r["date"])), evs(nome), n])
    return {"origens": srcs.lista, "od": od, "eventos": evs.lista, "ed": ed}


def coletar(c, s, e, allow_partial=False):
    slug = c["slug"]
    servicos = set(c.get("servicos", []))
    try:
        mod = carregar_fetch(slug)
    except Exception as ex:
        return slug, "ERRO", f"fetch script: {ex}"
    d0 = date.fromisoformat(s)
    dia = lambda iso: (date.fromisoformat(iso[:10]) - d0).days
    labels = Indice()
    out = {"versao": 3, "cliente": c.get("nome", slug), "cobertura": {"start": s, "end": e},
           "gerado_em": datetime.now().isoformat(timespec="seconds"), "meta": None, "google": None, "ga4": None}
    falhas = []
    fontes = []
    if "meta" in servicos and getattr(mod, "META_ACCOUNT", ""):
        fontes.append(("meta", lambda: coletar_meta(mod, s, e, dia, labels)))
    if "google" in servicos and getattr(mod, "GADS_CUSTOMER", ""):
        fontes.append(("google", lambda: coletar_google(mod, s, e, dia)))
    if "ga4" in servicos and getattr(mod, "GA4_PROPERTY", ""):
        fontes.append(("ga4", lambda: coletar_ga4(mod, s, e, dia)))
    for nome, fn in fontes:
        try:
            out[nome] = fn()
        except (Falha, subprocess.TimeoutExpired) as ex:
            falhas.append(str(ex).splitlines()[0][:160])
    if falhas and not allow_partial:
        return slug, "PULADO", " | ".join(falhas)
    out["labels"] = labels.lista
    cfg_path = CFG_DIR / f"{slug}.json"
    config = json.loads(cfg_path.read_text(encoding="utf-8")) if cfg_path.is_file() else {}
    config.setdefault("nome", c.get("nome", slug))
    out["config"] = config
    (PAGES / slug).mkdir(parents=True, exist_ok=True)
    txt = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    (PAGES / slug / "dados.json").write_text(txt, encoding="utf-8")
    gasto = sum(x[2] for x in (out["meta"] or {}).get("cd", [])) + sum(x[2] for x in (out["google"] or {}).get("cd", []))
    aviso = f" — PARCIAL: {' | '.join(falhas)}" if falhas else ""
    return slug, "OK", f"R$ {gasto:,.2f} no período · {len(txt) / 1024:,.0f} KB{aviso}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slug", action="append", default=[])
    ap.add_argument("--todos", action="store_true")
    ap.add_argument("--inicio", default=INICIO_PADRAO)
    ap.add_argument("--fim", help="padrão: ontem")
    ap.add_argument("--allow-partial", action="store_true")
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    s = a.inicio
    e = a.fim or (date.today() - timedelta(days=1)).isoformat()
    clientes = yaml.safe_load((ROOT / "clientes.yaml").read_text())["clientes"]
    if not a.todos:
        clientes = [c for c in clientes if c["slug"] in a.slug]
    if not clientes:
        sys.exit("Nenhum cliente selecionado (use --slug ou --todos)")
    print(f"Cobertura {s} → {e} · {len(clientes)} clientes\n", flush=True)

    def um(c):
        r = coletar(c, s, e, a.allow_partial)
        print(f"{r[1]:7} {r[0]:24} {r[2]}", flush=True)
        return r
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        res = list(ex.map(um, clientes))
    ok = sum(r[1] == "OK" for r in res)
    print(f"\n{ok}/{len(res)} OK")
    sys.exit(0 if ok == len(res) else 1)


if __name__ == "__main__":
    main()
