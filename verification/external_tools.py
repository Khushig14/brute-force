"""
external_tools.py - automates invoking Hashcat and John the Ripper as
subprocesses, instead of typing their commands by hand.
"""
import re
import subprocess


def _write_hashcat_input(accounts, path="output/hc_input.txt"):
    with open(path, "w") as f:
        for _, full_hash in accounts:
            f.write(full_hash + "\n")
    return path


def _write_john_input(accounts, path="output/john_input.txt"):
    with open(path, "w") as f:
        for username, full_hash in accounts:
            f.write(f"{username}:{full_hash}\n")
    return path


def run_hashcat(accounts, wordlist="data/rockyou.txt", binary="hashcat"):
    from agents.candidates import mutate

    hash_to_user = {full_hash: user for user, full_hash in accounts}
    input_file = _write_hashcat_input(accounts)
    cracked = {}

    def _try_wordlist(wlist_path):
        try:
            subprocess.run(
                [binary, "-m", "500", "-a", "0", input_file, wlist_path, "--quiet", "--force"],
                capture_output=True, text=True, timeout=600,
            )
            show = subprocess.run(
                [binary, "-m", "500", input_file, "--show"],
                capture_output=True, text=True, timeout=60,
            )
        except FileNotFoundError:
            print("[external_tools] hashcat not found on PATH -- skipping hashcat cross-check.")
            return
        except subprocess.TimeoutExpired:
            print(f"[external_tools] hashcat run against {wlist_path} timed out -- skipping.")
            return
        for line in show.stdout.splitlines():
            if ":" in line:
                hashpart, password = line.split(":", 1)
                user = hash_to_user.get(hashpart)
                if user:
                    cracked[user] = password

    # Attack 1: real breached-password dictionary (RockYou)
    _try_wordlist(wordlist)

    # Attack 2: username-based guesses -- same mutation logic as the
    # agent, fed to hashcat as its own wordlist, so hashcat can crack
    # username-reused passwords itself instead of relying on John.
    username_wordlist = "output/hc_username_wordlist.txt"
    seen = set()
    with open(username_wordlist, "w") as f:
        for username, _ in accounts:
            for guess in mutate(username):
                if guess not in seen:
                    seen.add(guess)
                    f.write(guess + "\n")
    _try_wordlist(username_wordlist)

    return cracked


def run_john(accounts, wordlist="data/rockyou.txt", binary="john", top_n=50000):
    input_file = _write_john_input(accounts)

    try:
        subprocess.run([binary, "--single", input_file],
                        capture_output=True, text=True, timeout=60)
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass

    capped_path = "output/john_wordlist_capped.txt"
    with open(wordlist, encoding="utf-8", errors="ignore") as src, \
         open(capped_path, "w") as dst:
        for i, line in enumerate(src):
            if i >= top_n:
                break
            dst.write(line)

    try:
        subprocess.run([binary, f"--wordlist={capped_path}", input_file],
                        capture_output=True, text=True, timeout=120)
    except FileNotFoundError:
        print("[external_tools] john not found on PATH -- skipping John cross-check.")
        return {}
    except subprocess.TimeoutExpired:
        print("[external_tools] john wordlist stage timed out -- using whatever it cracked so far.")

    try:
        show = subprocess.run([binary, "--show", input_file],
                               capture_output=True, text=True, timeout=30)
    except FileNotFoundError:
        return {}

    cracked = {}
    for line in show.stdout.splitlines():
        m = re.match(r"^([^:]+):([^:]*)", line)
        if m and m.group(1) in dict(accounts):
            cracked[m.group(1)] = m.group(2)
    return cracked
