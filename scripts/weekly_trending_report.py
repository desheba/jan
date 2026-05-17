#!/usr/bin/env python3
"""Fetches the weekly top trending GitHub repos and generates an HTML email report."""

import requests
from bs4 import BeautifulSoup
from datetime import datetime
import sys
import os


def fetch_trending_repos(limit=10):
    url = "https://github.com/trending?since=weekly"
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml",
        "Accept-Language": "en-US,en;q=0.9",
    }
    response = requests.get(url, headers=headers, timeout=30)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    articles = soup.find_all("article", class_="Box-row")

    repos = []
    for article in articles[:limit]:
        h2 = article.find("h2")
        if not h2:
            continue
        a_tag = h2.find("a")
        if not a_tag:
            continue
        repo_path = a_tag.get("href", "").strip("/")

        desc_p = article.find("p")
        description = desc_p.get_text(strip=True) if desc_p else "No description"

        # Stars gained this week — the last <span> in the bottom row
        stars_gained = "N/A"
        bottom_spans = article.select("div.f6 span")
        for span in reversed(bottom_spans):
            text = span.get_text(" ", strip=True)
            if "stars this week" in text:
                stars_gained = text.replace("stars this week", "").strip()
                # Normalise: "1,234" → "+1.2k"
                stars_gained = stars_gained.replace(",", "")
                try:
                    n = int(stars_gained)
                    if n >= 1000:
                        stars_gained = f"+{n/1000:.1f}k"
                    else:
                        stars_gained = f"+{n}"
                except ValueError:
                    stars_gained = f"+{stars_gained}"
                break

        # Language badge (first colored dot span)
        lang_span = article.find("span", itemprop="programmingLanguage")
        language = lang_span.get_text(strip=True) if lang_span else ""

        repos.append(
            {
                "name": repo_path,
                "description": description,
                "stars_gained": stars_gained,
                "language": language,
            }
        )

    return repos


def build_html(repos, date_str):
    lang_colors = {
        "Python": "#3572A5",
        "JavaScript": "#f1e05a",
        "TypeScript": "#2b7489",
        "Go": "#00ADD8",
        "Rust": "#dea584",
        "C++": "#f34b7d",
        "Java": "#b07219",
        "C": "#555555",
        "C#": "#178600",
        "Shell": "#89e051",
        "Ruby": "#701516",
        "Swift": "#ffac45",
        "Kotlin": "#F18E33",
        "Dart": "#00B4AB",
    }

    rows_html = ""
    for repo in repos:
        name = repo["name"]
        desc = repo["description"]
        stars = repo["stars_gained"]
        lang = repo["language"]
        lang_dot = ""
        if lang:
            color = lang_colors.get(lang, "#8b949e")
            lang_dot = (
                f'<span style="display:inline-block;width:10px;height:10px;'
                f'border-radius:50%;background:{color};margin-right:5px;'
                f'vertical-align:middle;"></span>'
                f'<span style="color:#8b949e;font-size:12px;">{lang}</span>'
            )

        rows_html += f"""
        <tr>
          <td style="padding:14px 0;border-bottom:1px solid #21262d;">
            <div style="display:flex;justify-content:space-between;align-items:flex-start;">
              <div style="flex:1;">
                <a href="https://github.com/{name}"
                   style="color:#58a6ff;text-decoration:none;font-weight:600;font-size:14px;">
                  {name}
                </a>
                <div style="color:#8b949e;font-size:13px;margin-top:4px;line-height:1.4;">
                  {desc}
                </div>
                <div style="margin-top:6px;">{lang_dot}</div>
              </div>
              <div style="min-width:60px;text-align:right;padding-left:16px;">
                <span style="color:#3fb950;font-weight:700;font-size:14px;">{stars}</span>
              </div>
            </div>
          </td>
        </tr>"""

    html = f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head>
<body style="margin:0;padding:0;background:#0d1117;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;">
  <table width="100%" cellpadding="0" cellspacing="0" style="background:#0d1117;padding:32px 16px;">
    <tr>
      <td align="center">
        <table width="600" cellpadding="0" cellspacing="0"
               style="background:#161b22;border-radius:12px;border:1px solid #21262d;overflow:hidden;">
          <!-- Header -->
          <tr>
            <td style="padding:28px 32px 20px;border-bottom:1px solid #21262d;">
              <div style="font-size:26px;font-weight:800;color:#e6edf3;line-height:1.2;">
                fastest growing<br>
                <span style="color:#e6edf3;">GitHub repos</span>
                <span style="color:#3fb950;"> this week</span>
              </div>
              <div style="color:#8b949e;font-size:12px;margin-top:8px;text-transform:uppercase;
                          letter-spacing:.05em;">{date_str}</div>
            </td>
          </tr>
          <!-- Repo list -->
          <tr>
            <td style="padding:0 32px;">
              <table width="100%" cellpadding="0" cellspacing="0">
                {rows_html}
              </table>
            </td>
          </tr>
          <!-- Footer -->
          <tr>
            <td style="padding:20px 32px;border-top:1px solid #21262d;">
              <p style="color:#8b949e;font-size:12px;margin:0;">
                Source: <a href="https://github.com/trending?since=weekly"
                           style="color:#58a6ff;">github.com/trending</a>
                &nbsp;·&nbsp; Generated automatically every week
              </p>
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>"""
    return html


def build_plain_text(repos, date_str):
    lines = [
        "FASTEST GROWING GITHUB REPOS THIS WEEK",
        date_str,
        "=" * 50,
        "",
    ]
    for repo in repos:
        lines.append(f"{repo['stars_gained']:>8}  {repo['name']}")
        lines.append(f"          {repo['description'][:80]}")
        lines.append(f"          https://github.com/{repo['name']}")
        lines.append("")
    lines.append("Source: https://github.com/trending?since=weekly")
    return "\n".join(lines)


def main():
    date_str = datetime.utcnow().strftime("%B %d, %Y").upper()
    print(f"Fetching GitHub trending repos ({date_str})…", flush=True)

    repos = fetch_trending_repos(limit=10)
    if not repos:
        print("ERROR: No repos found — page structure may have changed.", file=sys.stderr)
        sys.exit(1)

    print(f"Found {len(repos)} repos.", flush=True)

    html = build_html(repos, date_str)
    plain = build_plain_text(repos, date_str)

    out_dir = os.environ.get("REPORT_OUTPUT_DIR", "/tmp")
    html_path = os.path.join(out_dir, "trending_report.html")
    txt_path = os.path.join(out_dir, "trending_report.txt")

    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html)
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write(plain)

    print(f"Reports written to {html_path} and {txt_path}", flush=True)

    # Echo plain text to stdout for logs
    print("\n" + plain)


if __name__ == "__main__":
    main()
