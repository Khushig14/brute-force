# Brute-force & dictionary attack

A self-built, staged password-cracking agent that recovers weak Unix
MD5-crypt (`$1$`) passwords from Metasploitable2's `/etc/shadow`, then
**cross-verifies** its results against Hashcat and John the Ripper and
produces a forensic breakdown plus an HTML dashboard.

> Educational / lab use only. Targets are the deliberately vulnerable
> [Metasploitable2](https://docs.rapid7.com/metasploit/metasploitable-2/)
> system. Do not run this against hashes you are not authorised to test.

## What it does

1. **Agent** (`agents/`) — loads the shadow file, builds a candidate pool
   from a RockYou slice plus username mutations (leetspeak + suffixes),
   and verifies each guess with a pure-Python MD5-crypt implementation.
2. **Cross-tool verification** (`verification/external_tools.py`) — runs
   real Hashcat (`-m 500`) and John the Ripper on the same hashes and
   checks that all three tools agree.
3. **Forensic analysis** (`verification/forensic.py`) — scores each
   cracked password by length, character composition, username reuse,
   dictionary membership and predictable substitutions.
4. **Dashboard** (`dashboard/`) — renders `output/report.json` into a
   standalone `dashboard.html`.

## Project layout

```
.
├── main.py                     # entry point: runs the agent
├── verify_and_analyse.py       # cross-checks with hashcat + john, adds forensics
├── agents/
│   ├── agent.py                # staged cracking agent
│   ├── candidates.py           # username-mutation candidate generation
│   └── md5crypt.py             # pure-Python $1$ MD5-crypt
├── verification/
│   ├── external_tools.py       # hashcat / john subprocess automation
│   └── forensic.py             # password weakness breakdown
├── dashboard/
│   ├── generate_dashboard.py
│   └── dashboard.html          # generated report (committed as a sample)
├── data/
│   ├── shadow_hashes.txt       # Metasploitable2 /etc/shadow
│   └── rockyou.txt             # NOT committed — download separately (see below)
└── output/
    └── report.json             # combined results (committed as a sample)
```

## Setup

`rockyou.txt` is excluded from the repo because it is ~134 MB and exceeds
GitHub's 100 MB file limit. Download it into `data/` before running:

```bash
# Kali ships it compressed
gunzip -c /usr/share/wordlists/rockyou.txt.gz > data/rockyou.txt
```

Hashcat and John the Ripper must be on your `PATH` for the cross-tool
verification step (the agent itself needs only Python 3).

## Usage

```bash
python3 main.py --confirm              # run the agent -> output/report.json
python3 verify_and_analyse.py          # add cross-tool + forensic results
python3 dashboard/generate_dashboard.py  # build dashboard/dashboard.html
```

## Results (sample run)

6 of 7 accounts cracked (85.7%). Every cracked password was confirmed by
all three tools. `root` resisted the attack, showing that a strong
password was possible on the same system — the weak accounts reflect poor
practice, not a limitation of the host.
