# Changelog

## Unreleased

- Removed the default admin password. Sign-in now needs a password and signing key that you set
- Stored passwords with salted scrypt and protected every data route when sign-in is on
- Bound the server to this computer only by default
- Marked all made-up feed records with `[SAMPLE]` and gave those feeds their own status
- Showed feed failures as errors instead of "connected"
- Fixed the sanctions feed after its address moved, and the map tiles that asked for a key
- Insider threat alerts and scores now come from the detection rules
- Replaced real place names in the sample data with fictional ones
- Fixed installation, the first run without a `data` folder, and UTC times
- Added tests and a GitHub Actions workflow
- Updated Next.js and other packages with known security problems

## 1.4.0 (February 2026)

- Added the WMD and counterintelligence pages with sample data
- Added structured analysis prompts: competing hypotheses, key assumptions, and short briefs

## Earlier versions

- 1.3: clients for outside tools, plus Sigma and YARA scanning
- 1.0 to 1.2: feeds, dashboard, maps, alerts, audit log and backups
