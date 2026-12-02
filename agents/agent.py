"""agent.py - the staged cracking agent (validate -> load -> plan -> execute -> analyse)."""
import time
from dataclasses import dataclass, field
from pathlib import Path

from agents.md5crypt import verify
from agents.candidates import mutate


@dataclass
class AgentState:
    target_file: str
    confirmed: bool
    top_n: int = 14344395
    status: str = "created"
    error: str = ""
    accounts: list = field(default_factory=list)
    wordlist: list = field(default_factory=list)
    results: list = field(default_factory=list)


class CrackingAgent:
    def __init__(self, state: AgentState):
        self.state = state

    def validate_scope(self):
        s = self.state
        if not s.confirmed:
            s.status, s.error = "rejected", "Execution not confirmed."
            return
        if not Path(s.target_file).exists():
            s.status, s.error = "rejected", f"Target file not found: {s.target_file}"
            return
        s.status = "validated"

    def load_targets(self):
        s = self.state
        if s.status != "validated":
            return
        accounts = []
        with open(s.target_file) as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                fields = line.split(":")
                if len(fields) < 2 or not fields[1].startswith("$1$"):
                    continue
                accounts.append((fields[0], fields[1]))
        if not accounts:
            s.status, s.error = "rejected", "No crackable $1$ hashes found in target file."
            return
        s.accounts = accounts
        s.status = "loaded"
        print(f"[agent]   loaded {len(accounts)} crackable accounts: "
              f"{', '.join(u for u, _ in accounts)}")

    def plan_attack(self):
        s = self.state
        if s.status != "loaded":
            return
        for candidate_path in ("data/rockyou.txt", "rockyou.txt"):
            p = Path(candidate_path)
            if p.exists():
                words = []
                with p.open(encoding="utf-8", errors="ignore") as f:
                    for i, line in enumerate(f):
                        if i >= s.top_n:
                            break
                        w = line.rstrip("\n\r")
                        if w:
                            words.append(w)
                s.wordlist = words
                s.status = "planned"
                print(f"[agent]   loaded top {len(words)} RockYou passwords as candidate pool")
                return
        s.status, s.error = "rejected", "rockyou.txt not found in data/."

    def execute_cracking(self):
        s = self.state
        if s.status != "planned":
            return
        for username, full_hash in s.accounts:
            candidates = mutate(username) | set(s.wordlist)
            total_candidates = len(candidates)
            print(f"[agent]   attacking '{username}' -- {total_candidates:,} candidates queued")
            start = time.time()
            found, attempts = None, 0
            for guess in candidates:
                attempts += 1
                if attempts % 5000 == 0:
                    print(f"[agent]     ...{username}: {attempts:,}/{total_candidates:,} tried "
                          f"({attempts/total_candidates*100:.1f}%)")
                if verify(guess, full_hash):
                    found = guess
                    break
            elapsed = round(time.time() - start, 4)
            if found:
                print(f"[agent]   -> '{username}' CRACKED: '{found}' in {attempts:,} attempts ({elapsed}s)")
            else:
                print(f"[agent]   -> '{username}' resisted after {attempts:,} attempts ({elapsed}s)")
            s.results.append({
                "username": username, "hash": full_hash,
                "cracked": found is not None, "password": found,
                "attempts": attempts, "elapsed_seconds": elapsed,
            })
        s.status = "executed"

    def analyse_results(self):
        s = self.state
        if s.status != "executed":
            return
        cracked = sum(1 for r in s.results if r["cracked"])
        total = len(s.results)
        rate = (cracked / total * 100) if total else 0
        print(f"\n{'Username':<12} {'Cracked?':<10} {'Password':<15} {'Attempts':<10} {'Time (s)'}")
        print("-" * 65)
        for r in s.results:
            pw = r["password"] or "-"
            print(f"{r['username']:<12} {'YES' if r['cracked'] else 'NO':<10} "
                  f"{pw:<15} {r['attempts']:<10} {r['elapsed_seconds']}")
        print(f"\n{cracked}/{total} accounts cracked ({rate:.1f}%).")
        s.status = "complete"

    def run(self):
        for stage_name, stage_fn in [
            ("validate_scope", self.validate_scope),
            ("load_targets", self.load_targets),
            ("plan_attack", self.plan_attack),
            ("execute_cracking", self.execute_cracking),
            ("analyse_results", self.analyse_results),
        ]:
            print(f"[agent] stage: {stage_name}")
            start = time.time()
            stage_fn()
            print(f"[agent]   ({stage_name} took {time.time() - start:.3f}s)")
            if self.state.status == "rejected":
                print(f"[agent] REJECTED: {self.state.error}")
                break
        return self.state
