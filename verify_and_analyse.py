import json
from pathlib import Path

from verification.external_tools import run_hashcat, run_john
from verification.forensic import analyse

REPORT_FILE = Path("output/report.json")
SHADOW_FILE = Path("data/shadow_hashes.txt")
WORDLIST_FILE = Path("data/rockyou.txt")


def load_accounts(path):
    accounts = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            fields = line.split(":")
            if len(fields) < 2 or not fields[1].startswith("$1$"):
                continue
            accounts.append((fields[0], fields[1]))
    return accounts


def main():
    Path("output").mkdir(exist_ok=True)
    if not REPORT_FILE.exists():
        print("No output/report.json found. Run `python3 main.py --confirm` first.")
        return

    accounts = load_accounts(SHADOW_FILE)
    with REPORT_FILE.open() as f:
        report = json.load(f)
    agent_cracked = {r["username"]: r["password"] for r in report["cracking_results"] if r["cracked"]}

    print("[verify] running hashcat (automated, no manual typing)...")
    hashcat_cracked = run_hashcat(accounts, str(WORDLIST_FILE))
    print(f"[verify] hashcat cracked: {hashcat_cracked}")

    print("[verify] running John the Ripper (automated, no manual typing)...")
    john_cracked = run_john(accounts, str(WORDLIST_FILE))
    print(f"[verify] john cracked: {john_cracked}")

    all_usernames = set(agent_cracked) | set(hashcat_cracked) | set(john_cracked)
    cross_check = []
    for u in all_usernames:
        cross_check.append({
            "username": u,
            "agent": agent_cracked.get(u),
            "hashcat": hashcat_cracked.get(u),
            "john": john_cracked.get(u),
            "all_agree": len({agent_cracked.get(u), hashcat_cracked.get(u), john_cracked.get(u)}
                              - {None}) <= 1,
        })

    print("[verify] loading wordlist for forensic analysis...")
    with WORDLIST_FILE.open(encoding="utf-8", errors="ignore") as f:
        wordlist_set = {line.rstrip("\n\r").lower() for line in f}

    forensic_rows = [analyse(u, pw, wordlist_set) for u, pw in agent_cracked.items()]

    report["cross_tool_verification"] = cross_check
    report["forensic_analysis"] = forensic_rows
    with REPORT_FILE.open("w") as f:
        json.dump(report, f, indent=2)

    print("\n=== Cross-tool verification ===")
    for row in cross_check:
        print(f"  {row['username']}: agent={row['agent']} hashcat={row['hashcat']} "
              f"john={row['john']} all_agree={row['all_agree']}")

    print("\n=== Forensic breakdown ===")
    for row in forensic_rows:
        print(f"  {row['username']}: '{row['password']}' | length={row['length']} | "
              f"composition={row['composition']} | own_username={row['reused_own_username']} | "
              f"common_dict_word={row['is_common_dictionary_word']} | "
              f"predictable_substitution={row['predictable_substitution']}")

    print(f"\nSaved {REPORT_FILE} (cracking_results + cross_tool_verification + forensic_analysis)")


if __name__ == "__main__":
    main()
