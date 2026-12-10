#!/usr/bin/env python3
"""Daily check of the contact forms of ppcconsultancy.uk and googleadsfreelancer.com (.github/workflows/form-check.yml).

For each site it checks, without creating an enquiry:
  1. the contact page is up and its form posts to /api/lead, the receiver in worker.js;
  2. the receiver answers a post: an empty one must come back as 422 "Name and message are required.";
  3. the receiver's health: storage and email are configured, and no saved enquiry has been waiting for its email
     for more than two hours ("stuck"). Reading the health also makes the receiver retry unsent enquiries.
Any failure exits 1, so the workflow run fails and GitHub emails the repository owner.
"""
import json
import sys
import urllib.error
import urllib.request

SITES = ["https://ppcconsultancy.uk", "https://googleadsfreelancer.com"]
UA = "Mozilla/5.0 (compatible; form-check; github.com/diegozietek-commits/diwizi-reels)"


def call(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": UA, "Accept": "application/json, text/html", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except Exception as e:  # network error, timeout
        return 0, str(e)


def as_json(body):
    try:
        return json.loads(body)
    except ValueError:
        return None


def check(site):
    problems = []
    code, body = call(site + "/contact/")
    if code != 200:
        problems.append(f"contact page answered {code}")
    elif "send('/api/lead')" not in body:
        problems.append("the form on the contact page does not post to /api/lead")

    code, body = call(site + "/api/lead", data=b"probe=1", headers={"Origin": site, "Content-Type": "application/x-www-form-urlencoded"})
    j = as_json(body)
    if code != 422 or not j or j.get("message") != "Name and message are required.":
        problems.append(f"an empty post should be refused with 422 and the validation message, got {code}: {body[:120]!r}")

    code, body = call(site + "/api/lead")
    h = as_json(body)
    if code != 200 or not isinstance(h, dict):
        problems.append(f"health answered {code}: {body[:120]!r}")
    else:
        if not h.get("storage"):
            problems.append("storage is not available: enquiries are not being saved")
        if not h.get("email"):
            problems.append("email is not configured (secret LEAD_TO missing?): enquiries are saved but not sent to the inbox")
        if h.get("stuck"):
            problems.append(f"{h['stuck']} saved enquiry(ies) waiting for their email for more than two hours")
        print(f"  health: {h}")
    return problems


def main():
    failed = False
    for site in SITES:
        print(site)
        problems = check(site)
        for p in problems:
            print("  PROBLEM:", p)
        if not problems:
            print("  ok")
        failed = failed or bool(problems)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
