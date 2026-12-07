#!/usr/bin/env python3
"""Gibt ein kurzlebiges Installations-Token einer GitHub App aus (gueltig 1 Stunde).

Fuer Agenten, die lokal als Bot arbeiten:
  export APP_CLIENT_ID=Iv23...            # Client-ID der App
  export APP_PRIVATE_KEY_FILE=/pfad/app.pem
  export GH_TOKEN=$(python3 scripts/app_token.py)

Der Schluessel wird nur von openssl gelesen und nie ausgegeben.
"""
import base64
import json
import os
import subprocess
import sys
import time
import urllib.request

from ghapi import load

API = "https://api.github.com"


def b64(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=")


def call(path, token, method="GET"):
    req = urllib.request.Request(API + path, method=method, headers={
        "Authorization": "Bearer " + token,
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "platform-app-token",
    })
    with urllib.request.urlopen(req) as resp:
        return json.load(resp)


def main():
    client_id = os.environ.get("APP_CLIENT_ID")
    key_file = os.environ.get("APP_PRIVATE_KEY_FILE")
    if not client_id or not key_file:
        sys.exit("APP_CLIENT_ID und APP_PRIVATE_KEY_FILE muessen gesetzt sein.")
    org = load("config/repos.json")["org"]
    now = int(time.time())
    unsigned = b64(json.dumps({"alg": "RS256", "typ": "JWT"}).encode()) + b"." + \
        b64(json.dumps({"iat": now - 60, "exp": now + 540, "iss": client_id}).encode())
    sig = subprocess.run(["openssl", "dgst", "-sha256", "-sign", key_file],
                         input=unsigned, capture_output=True, check=True).stdout
    jwt = (unsigned + b"." + b64(sig)).decode()
    installation = call("/orgs/%s/installation" % org, jwt)
    token = call("/app/installations/%s/access_tokens" % installation["id"], jwt, "POST")
    print(token["token"])


if __name__ == "__main__":
    main()
