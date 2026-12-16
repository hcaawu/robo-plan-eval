"""End to end: the offline dry run produces replayable traces and reports whose numbers all verify."""
import re
import subprocess
import sys


def test_dryrun_and_report_check_catches_tampering(tmp_path):
    run = tmp_path / "dry"
    out = subprocess.run([sys.executable, "-m", "bench", "dryrun", "--run-dir", str(run), "--sizes", "8", "--seeds", "1",
                          "--samples", "2"], capture_output=True, text=True)
    assert out.returncode == 0, out.stdout + out.stderr
    assert "0 mismatch" in out.stdout and "reproduce exactly" in out.stdout

    def check():
        return subprocess.run([sys.executable, "-m", "bench", "check", "--run-dir", str(run)], capture_output=True, text=True)

    html = (run / "report.html").read_text()
    m = re.search(r'(<span class="num" data-sid="[^"]+"[^>]*>)([^<]+)(</span>)', html)
    (run / "report.html").write_text(html[:m.start(2)] + "999" + html[m.end(2):])
    r = check()
    assert r.returncode == 1 and "MISMATCH report.html" in r.stdout

    (run / "report.html").write_text(html)
    md = (run / "report.md").read_text()
    m = re.search(r"([0-9][0-9.,]*%?)<!--", md)
    (run / "report.md").write_text(md[:m.start(1)] + "999" + md[m.end(1):])
    r = check()
    assert r.returncode == 1 and "MISMATCH report.md" in r.stdout


def test_every_number_is_cited_and_notes_are_few(tmp_path):
    run = tmp_path / "dry"
    subprocess.run([sys.executable, "-m", "bench", "dryrun", "--run-dir", str(run), "--sizes", "8", "--seeds", "1",
                    "--samples", "2"], capture_output=True, text=True, check=True)
    md = (run / "report.md").read_text()
    numbers = len(re.findall(r"<!--[^\s>]+-->", md))
    notes = len(re.findall(r"^\[\^\d+\]:", md, re.M))
    assert numbers > 100 and notes < numbers / 10


def test_report_leads_with_key_messages_and_folds_details(tmp_path):
    run = tmp_path / "dry"
    subprocess.run([sys.executable, "-m", "bench", "dryrun", "--run-dir", str(run), "--sizes", "8", "--seeds", "1",
                    "--samples", "2"], capture_output=True, text=True, check=True)
    for name in ("report.html", "report.md"):
        text = (run / name).read_text()
        assert text.index("Key messages") < text.index("<details")          # messages come first, open
        assert text.count("<details") == text.count("</details>") >= 6      # details are folded and balanced
        assert "<details open" not in text                                  # collapsed by default
