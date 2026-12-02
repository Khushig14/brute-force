import argparse
import json
from pathlib import Path

from agents.agent import AgentState, CrackingAgent

REPORT_FILE = Path("output/report.json")

if __name__ == "__main__":
    Path("output").mkdir(exist_ok=True)

    parser = argparse.ArgumentParser(description="Task 4 self-built cracking agent")
    parser.add_argument("--target", default="data/shadow_hashes.txt")
    parser.add_argument("--confirm", action="store_true", required=True)
    parser.add_argument("--top-n", type=int, default=14344395)
    args = parser.parse_args()

    state = AgentState(target_file=args.target, confirmed=args.confirm, top_n=args.top_n)
    final_state = CrackingAgent(state).run()

    report = {}
    if REPORT_FILE.exists():
        with REPORT_FILE.open() as f:
            report = json.load(f)
    report["cracking_results"] = final_state.results

    with REPORT_FILE.open("w") as f:
        json.dump(report, f, indent=2)
    print(f"\nSaved {REPORT_FILE}")
