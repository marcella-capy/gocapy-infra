#!/usr/bin/env python3
"""Manual SiteGround mailbox setup: build the 5-per-domain mailbox list, write the
Portuguese how-to comment (add the website in SiteGround first, then create each
email by hand - no console script), and optionally post it as Kodie + save the CSVs.

Default is PREVIEW ONLY (prints the comment). Nothing is posted or saved without --post.

Usage:
  # domains read from the task's description + comments, client inferred from the domain
  manual_mailboxes.py --task 86bd2hdab
  # explicit groups (client must be a key of BDRS below)
  manual_mailboxes.py --task 86bd2hdab --group "Tech-Max:tech-maxmachining.com,tech-maxprecision.com"
  # skip a domain the task mentions
  manual_mailboxes.py --task 86bd2hdab --exclude atwallworks.com
  # after Marcella's yes in chat
  manual_mailboxes.py --task 86bd2hdab --post
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

CLICKUP_CALL = (Path.home() / ".claude/plugins/marketplaces/gocapy-claude-plugin/go-capy-outreach"
                / "skills/clickup/scripts/clickup_call.py")
ACCOUNTS_ROOT = Path(r"G:\Shared drives\Capy Outreach\Cold Email Accounts")
DEFAULT_PASSWORD = "NewAirton@19642026!"

# client -> (BDR first, BDR last, shared-drive folder). Keep in sync with siteground/SKILL.md.
BDRS = {
    "Tech-Max": ("Stephanie", "Nunes", "TMX"),
    "General Foundry": ("Luciana", "Reis", "GF"),
    "VRC": ("Larissa", "Tavares", "VRC"),
    "Megatech": ("Carine", "Oliveira", "Megatech"),
    "Harvey Vogel": ("Julia", "Brooks", "HV"),
    "Shellcast": ("Luiza", "Campos", "Shellcast"),
    "Franklin Casting": ("Camila", "Andrade", "FC"),
    "Patriot Forge": ("Juliana", "Matos", "Patriot"),
    "L&P Machining": ("Sofia", "Alvarez", "LNP"),
    "Alpha Grainger": ("Diana", "Brunel", "AG"),
    "ATW": ("Karine", "Diaz", "ATW"),
    "Capy Capital": ("Marcella", "Lobo", "Capy"),
}
# domain keyword -> client, for --task inference. First match wins.
DOMAIN_HINTS = [
    ("tech-max", "Tech-Max"), ("techmax", "Tech-Max"),
    ("lnp", "L&P Machining"),
    ("atwall", "ATW"), ("atw", "ATW"),
    ("generalfoundry", "General Foundry"), ("general-foundry", "General Foundry"),
    ("shellcast", "Shellcast"), ("franklin", "Franklin Casting"),
    ("patriot", "Patriot Forge"), ("harvey", "Harvey Vogel"), ("hvmc", "Harvey Vogel"),
    ("vrc", "VRC"), ("megatech", "Megatech"), ("alpha", "Alpha Grainger"),
]
DOMAIN_RE = re.compile(r"\b([a-z0-9][a-z0-9\-]*\.(?:com|net|co|io|us|org|biz))\b", re.I)
SKIP_DOMAINS = {"clickup.com", "siteground.net", "siteground.com", "gocapy.com", "capymfg.com"}


def cu(method: str, path: str, body: dict | None = None) -> dict:
    cmd = [sys.executable, str(CLICKUP_CALL), method, path]
    if body is not None:
        cmd += ["--body", json.dumps(body, ensure_ascii=False)]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        sys.exit(f"ClickUp call failed ({method} {path}): {r.stderr.strip() or r.stdout.strip()}")
    try:
        return json.loads(r.stdout or "{}")
    except json.JSONDecodeError:
        return {}


def prefixes(first: str, last: str) -> list[str]:
    f, l = first.lower(), last.lower()
    out = [f, f"{f}.{l}", f"{f[0]}{l}", f"{f}{l[0]}", f"{l}{f[0]}"]
    return list(dict.fromkeys(out))


def domains_from_task(task_id: str) -> list[str]:
    t = cu("GET", f"/task/{task_id}")
    text = (t.get("description") or "") + "\n"
    c = cu("GET", f"/task/{task_id}/comment")
    for cm in c.get("comments", []):
        text += (cm.get("comment_text") or "") + "\n"
    found = [d.lower() for d in DOMAIN_RE.findall(text)]
    return [d for d in dict.fromkeys(found) if d not in SKIP_DOMAINS]


def infer_client(domain: str) -> str | None:
    for key, client in DOMAIN_HINTS:
        if key in domain:
            return client
    return None


def build_comment(groups: dict[str, list[str]], password: str) -> str:
    n_dom = sum(len(v) for v in groups.values())
    n_acc = sum(len(v) * len(prefixes(*BDRS[c][:2])) for c, v in groups.items())
    lines = [
        f"Novos e-mails para criar - {n_dom} domínios, {n_acc} contas",
        f"Senha para todas as contas: {password}",
        "",
        "Passo 1 - Adicionar o site no SiteGround (um domínio por vez)",
        "1. Entre no SiteGround > Websites > New Website.",
        "2. Escolha Existing Domain e digite o domínio.",
        "3. Em \"Choose Application\", selecione Skip & Create Empty Site.",
        "4. Finalize até o site aparecer na lista de Websites.",
        "5. Confirme que o domínio está apontando para o SiteGround (nameservers "
        "ns1.siteground.net e ns2.siteground.net). Se não estiver, avise a Marcella antes de continuar.",
        "",
        "Passo 2 - Criar os e-mails manualmente",
        "1. No site, clique em Site Tools > Email > Accounts.",
        "2. Confira no canto superior esquerdo se o domínio certo está selecionado.",
        "3. Em \"Account Name\", digite só o começo do e-mail (a parte antes do @). "
        "O SiteGround completa o @domínio.",
        "4. Cole a senha acima e clique em CREATE.",
        "5. Repita para os 5 nomes do domínio, depois troque de domínio e faça de novo.",
    ]
    for client, doms in groups.items():
        first, last, _ = BDRS[client]
        lines += ["", f"{client} - {first} {last}",
                  (" e ".join([", ".join(doms[:-1]), doms[-1]]) if len(doms) > 1 else doms[0]) + ":",
                  " · ".join(prefixes(first, last))]
    lines += ["", "Quando terminar, responda aqui com \"pronto\" para seguirmos com o aquecimento (warmup)."]
    return "\n".join(lines)


def save_csvs(groups: dict[str, list[str]], password: str) -> list[Path]:
    stamp = dt.date.today().strftime("%m.%d.%y")
    written = []
    for client, doms in groups.items():
        first, last, folder = BDRS[client]
        d = ACCOUNTS_ROOT / folder
        d.mkdir(parents=True, exist_ok=True)
        p = d / f"{folder}_{stamp}_{first}.csv"
        with p.open("w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["first_name", "last_name", "email", "password",
                        "smtp_host", "smtp_port", "imap_host", "imap_port"])
            for dom in doms:
                for pre in prefixes(first, last):
                    w.writerow([first, last, f"{pre}@{dom}", password,
                                f"mail.{dom}", 465, f"mail.{dom}", 993])
        written.append(p)
    return written


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--task", required=True, help="ClickUp task id to read domains from / post on")
    ap.add_argument("--group", action="append", default=[],
                    help='"Client:dom1,dom2" (overrides reading domains from the task)')
    ap.add_argument("--exclude", action="append", default=[], help="domain to leave out")
    ap.add_argument("--password", default=DEFAULT_PASSWORD)
    ap.add_argument("--post", action="store_true", help="post the comment as Kodie + save CSVs")
    ap.add_argument("--no-csv", action="store_true", help="with --post: skip the shared-drive CSVs")
    a = ap.parse_args()

    groups: dict[str, list[str]] = {}
    if a.group:
        for g in a.group:
            client, _, doms = g.partition(":")
            client = client.strip()
            if client not in BDRS:
                sys.exit(f"Unknown client '{client}'. Known: {', '.join(BDRS)}. Add it to BDRS first.")
            groups.setdefault(client, []).extend(x.strip().lower() for x in doms.split(",") if x.strip())
    else:
        unknown = []
        for dom in domains_from_task(a.task):
            client = infer_client(dom)
            if client:
                groups.setdefault(client, []).append(dom)
            else:
                unknown.append(dom)
        if unknown:
            sys.exit("Can't tell which client these domains belong to: " + ", ".join(unknown)
                     + '\nRe-run with --group "Client:domain,..." for each client.')
    excl = {e.lower() for e in a.exclude}
    groups = {c: [d for d in v if d not in excl] for c, v in groups.items()}
    groups = {c: list(dict.fromkeys(v)) for c, v in groups.items() if v}
    if not groups:
        sys.exit("No domains found.")

    comment = build_comment(groups, a.password)
    print(comment)
    if not a.post:
        print("\n[preview only - re-run with --post after Marcella's yes]")
        return 0
    cu("POST", f"/task/{a.task}/comment", {"comment_text": comment, "notify_all": False})
    print(f"\nPosted on task {a.task} (as Kodie).")
    if not a.no_csv:
        for p in save_csvs(groups, a.password):
            print(f"Saved {p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
