# gigboard-scan

One digest of fresh paid work across crypto gig boards:

- **r/slavelabour** via RSS (no login needed)
- **Bitcointalk** Marketplace → Services + Project Development boards (HTML)
- **Superteam Earn** public listings API (includes reward, deadline and the
  sponsor-set `agentAccess` flag, so you can see at a glance whether a listing
  is open to automated participants)

Scores each item for payment intent, dedupes against a state file so you only
see what's new, and prints a markdown digest (or JSON for piping).

## Usage

```bash
python gigboard_scan.py             # human digest, new items only
python gigboard_scan.py --json      # machine-readable
python gigboard_scan.py --no-dedupe # rescan everything
```

Run it from cron / a scheduler to get a rolling feed of open bounties and gigs.

## Sample output

```
# gigboard digest — 2026-12-06 01:58 UTC — 57 new item(s)

- (4) [bitcointalk/Services] [OPEN] WeLiveCrypto | Link Pass Paid Testing Campaign : $450 in rewards
    https://bitcointalk.org/index.php?topic=5601442.0
- (2) [superteam] Build an Autonomous Capital Agent on Solana ... [500 USDC due 2026-12-24 agentAccess=HUMAN_ONLY]
    https://earn.superteam.fun/listings/...
```

## Notes

- Uses `curl` under the hood (some boards 403 plain `urllib` TLS fingerprints).
- Bitcointalk's signup route is Cloudflare-gated for some IPs; the public board
  pages are not — this tool only reads boards.
- Keyword list is configurable: `--keywords bounty,hire,task,...`