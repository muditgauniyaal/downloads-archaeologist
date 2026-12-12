<p align="center"><img src="assets/logo.svg" alt="downloads-archaeologist" width="720"></p>

**Dig up your Downloads folder.**

Somewhere in there is a 480 MB `untitled.zip` from 2022, three copies of `final_v2_REAL.pdf`, installers for apps you already installed, and screenshot sediment from a night you do not remember. This tool excavates all of it and reports back: oldest artefacts, biggest files, duplicate groups, sediment layers by category, files with "final" in the name, and an estimate of what you could reclaim.

**It deletes nothing.** There is no delete flag, on purpose, and the test suite fails if delete code ever appears. It digs, it reports, you hold the shovel.

![Example card](examples/downloads-card.svg)

## Run it

```bash
git clone https://github.com/muditgauniyaal/downloads-archaeologist
cd downloads-archaeologist
python3 downloads_archaeologist.py            # defaults to ~/Downloads
python3 downloads_archaeologist.py ~/Desktop  # or any folder
python3 downloads_archaeologist.py --demo     # fictional excavation
```

Or install it:

```bash
pipx install git+https://github.com/muditgauniyaal/downloads-archaeologist
downloads-archaeologist --recursive --hash
```

Python 3.10+, zero dependencies. `--recursive` digs subfolders. `--hash` finds exact duplicates by content, not just by name. `--markdown`, `--json` and `--card` work as usual.

```text
  ⛏️ DOWNLOADS-ARCHAEOLOGIST  -  10 files, 592.8 MB

  Verdict: Mild clutter. A weekend cleanup would fix it.
  Shame score: 22/100   Estimated reclaimable: 101.8 MB

  Oldest artefacts:
    2022-11-19  untitled.zip  (480.0 MB)
    2023-05-20  ChromeSetup.exe  (1.4 MB)

  Duplicate groups: 1 (8.4 MB of copies)
           8.4 MB wasted: final_v2_REAL.pdf, final_v2_REAL (1).pdf, final_v2_REAL (2).pdf

  Files with 'final' in the name: 4
```

Demo files are fictional. Yours will be worse.

## Privacy

Local only. There is no server, no account, no telemetry and no network call in this tool. Nothing you run it on is uploaded, stored, logged or seen by anyone but you. The only file it ever writes is a card you explicitly ask for with `--card`.

## Tests

```bash
python3 -m unittest discover -s tests
```

## Disclaimer

Provided "as is", without warranty of any kind. This is a small open-source tool for information and entertainment. The reclaimable figure is an estimate, not advice. The author is not responsible for anything that follows from using it: not for decisions you make, conclusions you draw, files you choose to delete afterwards, data you lose, or outcomes of any kind. You use it entirely at your own risk. Check before you delete anything, especially the untitled.zip. It is always the important one.

## Support

If this was useful or made you laugh, there is a tip jar at [ko-fi.com/muditgauniyaal](https://ko-fi.com/muditgauniyaal).

MIT. Roast responsibly.
